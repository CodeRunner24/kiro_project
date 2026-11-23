"""Download the OFL fonts used by the R-29 UI concept mockups from github.com/google/fonts (main branch)."""
import hashlib
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fonts")
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FILES = {
    "creepster/Creepster-Regular.ttf": "Creepster-Regular.ttf",
    "creepster/OFL.txt": "OFL-Creepster.txt",
    "nunito/Nunito%5Bwght%5D.ttf": "Nunito-wght.ttf",
    "nunito/OFL.txt": "OFL-Nunito.txt",
    "fredoka/Fredoka%5Bwdth,wght%5D.ttf": "Fredoka-wdth-wght.ttf",
    "fredoka/OFL.txt": "OFL-Fredoka.txt",
    "patrickhand/PatrickHand-Regular.ttf": "PatrickHand-Regular.ttf",
    "patrickhand/OFL.txt": "OFL-PatrickHand.txt",
    "metalmania/MetalMania-Regular.ttf": "MetalMania-Regular.ttf",
    "metalmania/OFL.txt": "OFL-MetalMania.txt",
    "atkinsonhyperlegible/AtkinsonHyperlegible-Regular.ttf": "AtkinsonHyperlegible-Regular.ttf",
    "atkinsonhyperlegible/AtkinsonHyperlegible-Bold.ttf": "AtkinsonHyperlegible-Bold.ttf",
    "atkinsonhyperlegible/OFL.txt": "OFL-AtkinsonHyperlegible.txt",
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for src, dst in FILES.items():
        data = urllib.request.urlopen(BASE + src, timeout=30).read()
        with open(os.path.join(OUT, dst), "wb") as f:
            f.write(data)
        print(dst, len(data), hashlib.sha256(data).hexdigest()[:12])
