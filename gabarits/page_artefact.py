"""Gabarit des tests d'une page livrée en artefact (REQ-USINE-019).

À recopier dans `tests/web/conftest.py`. La page assemblée comme à la publication est ouverte
dans Chrome ; `claude.use("db")` et `claude.use("sample")` sont simulés, sans aucun appel réel.

    @pytest.mark.req("REQ-IHM-001")
    @pytest.mark.navigateur
    @pytest.mark.claude_echec
    def test_echec_de_claude(ouvrir):
        page = ouvrir(base={"notes/a": {"valeur": 3}}, claude={"erreur": "rate_limited"})
        page.click("#analyser")
        ...

`claude` : {"texte": "…"}, {"texte": "…", "incomplet": True}, {"erreur": "<code>"} ou None
(Claude indisponible) ; `base=None` : base indisponible. `page.evaluate("simule.base")` et
`page.evaluate("simule.demandes")` rendent l'état de la base et les demandes faites à Claude.
"""

import functools
import json
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ASSEMBLEUR = Path(".usine/scripts/artefact.py")

SIMULATEUR = """
(() => {
  const {base, claude: reponse} = __ETAT__;
  const abonnes = [];
  const simule = window.simule = {base: base && {...base}, demandes: []};
  const copie = v => JSON.parse(JSON.stringify(v));
  const instantane = chemin => ({
    id: chemin.split('/').pop(), exists: chemin in simule.base,
    data: () => chemin in simule.base ? copie(simule.base[chemin]) : undefined,
    metadata: {fromCache: false},
  });
  const change = () => abonnes.forEach(f => f());
  const ecoute = (lire, suite) => {
    const f = async () => suite(await lire());
    abonnes.push(f); f();
    return () => abonnes.splice(abonnes.indexOf(f), 1);
  };
  const doc = chemin => {
    const d = {
      id: chemin.split('/').pop(),
      get: async () => instantane(chemin),
      set: async v => { simule.base[chemin] = copie(v); change(); },
      update: async v => {
        if (!(chemin in simule.base)) throw {code: 'not_found', message: chemin};
        Object.assign(simule.base[chemin], copie(v)); change();
      },
      delete: async () => { delete simule.base[chemin]; change(); },
      onSnapshot: suite => ecoute(() => instantane(chemin), suite),
    };
    return d;
  };
  const collection = nom => {
    const get = async () => {
      const docs = Object.keys(simule.base).sort()
        .filter(c => c.startsWith(nom + '/') && !c.slice(nom.length + 1).includes('/'))
        .map(instantane);
      return {docs, size: docs.length, empty: !docs.length, metadata: {fromCache: false}};
    };
    return {
      get, doc: id => doc(nom + '/' + id), onSnapshot: suite => ecoute(get, suite),
      add: async v => { const d = doc(nom + '/' + crypto.randomUUID()); await d.set(v); return d; },
    };
  };
  const sample = async (demande, options) => {
    simule.demandes.push({demande: copie(demande), webSearch: !!(options || {}).webSearch});
    if (reponse.erreur) throw {code: reponse.erreur, message: 'simulé'};
    return {text: reponse.texte, truncated: !!reponse.incomplet, sources: reponse.sources || []};
  };
  sample.json = async (demande, options) => JSON.parse((await sample(demande, options)).text);
  sample.limits = async () => ({webSearch: true});
  const espaces = {db: simule.base && {doc, collection}, sample: reponse && sample};
  window.claude = {use: async nom => espaces[nom] || null};
})();
"""


@pytest.fixture(scope="session")
def page_assemblee(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("page")
    commande = [sys.executable, str(ASSEMBLEUR), "assembler", str(dossier), "--essai"]
    subprocess.run(commande, check=True, capture_output=True, text=True)  # noqa: S603
    return dossier


class _Muet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="session")
def adresse(page_assemblee):
    serveur = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(_Muet, directory=str(page_assemblee))
    )
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{serveur.server_port}/"
    serveur.shutdown()


@pytest.fixture(scope="session")
def navigateur():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pilote:
        chrome = pilote.chromium.launch(channel="chrome")
        yield chrome
        chrome.close()


@pytest.fixture
def ouvrir(navigateur, adresse):
    """Ouvre la page ; toute erreur JavaScript non rattrapée fait échouer le test."""
    contextes, erreurs = [], []

    def _ouvrir(base=None, claude=None, largeur=390, hauteur=844):
        contexte = navigateur.new_context(viewport={"width": largeur, "height": hauteur})
        contextes.append(contexte)
        # Aucun appel hors de la page : ni réseau réel, ni service tiers.
        contexte.route(lambda url: not url.startswith(adresse), lambda route: route.abort())
        etat = json.dumps({"base": base, "claude": claude})
        contexte.add_init_script(SIMULATEUR.replace("__ETAT__", etat))
        page = contexte.new_page()
        page.on("pageerror", lambda erreur: erreurs.append(str(erreur)))
        page.goto(adresse)
        return page

    yield _ouvrir
    for contexte in contextes:
        contexte.close()
    if erreurs:
        pytest.fail(f"erreurs JavaScript : {erreurs}")
