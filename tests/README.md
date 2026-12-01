# Tests

GitHub runs `smoke_test.py` on a Windows and a Mac computer after every change (see `.github/workflows/test.yml`):
a clean install with `install.ps1` or `install.sh`, then a full edit of a short test video.

`presenter.mp4` is a 2-second AI-made video clip, made for this test. It is not a real person. The speech is made
during the test by the computer's own voice (Windows speech or macOS `say`), so no recording of anyone is stored here.
