import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMPLATES = os.path.join(ROOT, "i18n", "templates")

# On phones .nav-links is an overlay panel; only a closed <details class="nav-menu"> hides it.
CLOSED_MENU = re.compile(
    r'<details class="nav-menu">\s*<summary class="nav-toggle"[^>]*>(?:(?!</summary>).)*</summary>\s*<div class="nav-links">',
    re.S)

def test_every_template_starts_with_the_phone_menu_closed():
    checked = []
    for name in sorted(os.listdir(TEMPLATES)):
        html = open(os.path.join(TEMPLATES, name), encoding="utf-8").read()
        if 'class="nav-links"' in html:
            assert CLOSED_MENU.search(html), name
            checked.append(name)
    assert "privacy.html" in checked

def test_privacy_page_menu_is_closed_in_every_language():
    subprocess.run([sys.executable, "i18n/build_i18n.py"], cwd=ROOT, check=True)
    for lang in ["", "zh-Hans", "zh-Hant", "ja", "ko", "es", "fr", "ru"]:
        html = open(os.path.join(ROOT, "docs", lang, "privacy.html"), encoding="utf-8").read()
        assert CLOSED_MENU.search(html), lang or "en-US"
