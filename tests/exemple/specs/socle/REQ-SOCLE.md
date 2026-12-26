# Socle — exigences

## REQ-SOCLE-001 — Sonde de disponibilité

- **Statut** : validée
- **Contexte** : surveillance.

### Règle

| Condition | Résultat |
|---|---|
| `GET /health` | 200, `{"status": "ok"}` |

### Critères d'acceptation

- `GET /health` renvoie 200 et `{"status": "ok"}`.

## REQ-SOCLE-002 — Page d'accueil

- **Statut** : validée
- **Contexte** : point d'entrée.

### Règle

| Condition | Résultat |
|---|---|
| `GET /` | Page HTML (200) affichant « Exemple » |

### Critères d'acceptation

- `GET /` renvoie 200 et une page qui contient « Exemple ».
