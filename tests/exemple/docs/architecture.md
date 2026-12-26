# Architecture de Exemple

Fichier généré par `scripts/gen_architecture.py` depuis `specs/architecture.yaml`.
Ne pas l'éditer à la main.

```mermaid
flowchart LR
  socle["Socle<br/>2/2 exigences validées"]
  calcul["Calcul sensible<br/>1/1 exigences validées<br/>⚠ calcul"]
  interface["Écrans<br/>1/1 exigences validées"]
  calcul -->|resultat| interface
  style socle fill:#dcfce7,stroke:#16a34a
  style calcul fill:#dcfce7,stroke:#16a34a
  style interface fill:#dcfce7,stroke:#16a34a
```

| Module | Statut | Zone sensible | Fiche |
|---|---|---|---|
| Socle | actif | — | [module.md](../specs/socle/module.md) |
| Calcul sensible | actif | calcul | [module.md](../specs/calcul/module.md) |
| Écrans | actif | — | [module.md](../specs/interface/module.md) |
