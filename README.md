# Spectra Modules

Spectra masaüstü framework'ü için resmî modül deposu (registry).

- **Dallar:** `main` (stabil, GitHub Pages'e yayınlanır) · `community` (topluluk katkıları ön inceleme).
- **Yayın adresi:** `https://sirius-b1t3.github.io/spectra-modules/index.json` *(repo ayarlarında Pages kaynağı `gh-pages` dalı seçilir)*.
- **Kullanım:**
  ```bash
  spectra add system@^1.1.0
  spectra modules list
  ```
- **Testler:** `PYTHONPATH=../spectra python3 -m unittest discover -s tests -t . -v`
- **Lisans:** [GPL-3.0](LICENSE)
