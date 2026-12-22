# Résultats historiques

Résultats de génération produits le 2026-12-16, avant la configuration unique : ils n'ont
pas d'empreinte ni de commit. Ils sont gardés comme trace des décisions prises.

| Fichier | Prompt | Score qwen2.5:3b | Score qwen2.5:7b |
|---|---|---|---|
| `resultats_prompt_v1.json` | `prompts/v1.txt` | 70 % | 55 % |
| `resultats_prompt_v2.json` | `prompts/v2.txt` | 30 % | 65 % |

Configuration reconstituée après coup : recherche à K=3 (3 pages fournies par question),
mêmes morceaux que l'empreinte d'index `d33562d4`, génération sur Colab (GPU T4) avec
`temperature=0`, `num_ctx=4096`, `num_predict=500`. Version d'Ollama non enregistrée.

Notes mises à la main : 1 juste, 0,5 incomplet, 0 faux, sur 10 questions.

À retenir : le prompt v2 améliore le 7b mais fait chuter le 3b, qui répond trop souvent
« Cette information n'est pas dans la documentation ».
