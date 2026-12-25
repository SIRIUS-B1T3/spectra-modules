# Katkı Rehberi (`spectra-modules`)

1. Yeni modüller `modules/<id>/` altına `module.json` ve giriş noktası (`__init__.py`) ile eklenir.
2. **Yayınlanmış sürümler değişmezdir (immutable):** aynı `(id, version)` içeriği değiştirilemez; her değişiklik için SemVer sürümü artırılır.
3. PR açmadan önce doğrulayın:
   ```bash
   spectra registry validate modules/<id>
   PYTHONPATH=../spectra python3 -m unittest discover -s tests -t . -v
   ```
4. Topluluk katkıları `community` dalına, inceleme sonrası stabil sürümler `main` dalına alınır.
