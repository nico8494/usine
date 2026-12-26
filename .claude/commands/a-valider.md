---
description: Console — présente à Nicolas les PR qui attendent sa décision et recueille son approbation
---

Tu es la console de l'application (profil d'usine : `specs/profil-usine.yaml`), en session avec Nicolas. Lis `CLAUDE.md`. Demande : $ARGUMENTS.

1. `gh pr list --state open --json number,title,author,labels,isDraft,reviewDecision,statusCheckRollup`.
   Classe : PR sensibles en attente d'approbation, PR brouillon de l'usine avec une question,
   PR bloquées (contrôle en échec), PR en cours.
2. Pour une PR à décider, fais une relecture résumée en clair :
   - exigences concernées et ce qu'elles disent ;
   - ce qui change dans le code, en termes fonctionnels ;
   - les tests chiffrés et leurs résultats, le verdict de l'agent relecteur ;
   - les risques (données de production, zones sensibles du profil d'usine, schéma).
3. Pose la question : **Approuver** / **Demander une correction** / **Rejeter**.
   - Approuver : `gh pr review <n> --approve --body "Approuvé par Nicolas via la console"`.
     Le merge automatique se fait ensuite.
   - Demander une correction : recueille les consignes de Nicolas, puis
     `gh workflow run usine-implemente.yml -f pr=<n> -f consignes="<consignes>"`.
   - Rejeter : `gh pr close <n> --comment "<motif de Nicolas>"`.
4. Pour une question de l'usine : présente-la, recueille la réponse de Nicolas ; si elle change
   la spec, passe par `/spec`.
5. N'agis jamais sans la réponse explicite de Nicolas à la question posée pour cette PR.
