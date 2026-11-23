import re
import requests

for page in ["https://kenney.nl/assets/nature-kit", "https://kenney.nl/assets/castle-kit"]:
    h = requests.get(page, timeout=20).text
    zips = sorted(set(re.findall(r"https?://[^\"'\s]+\.zip", h)))
    links = sorted(set(re.findall(r'href="([^"]*(?:download|\.zip)[^"]*)"', h)))
    i = h.find("License")
    lic = " ".join(re.sub(r"<[^>]+>", " ", h[i:i + 600]).split()[:25])
    print(page, "\n zips:", zips, "\n links:", links[:6], "\n license:", lic)
