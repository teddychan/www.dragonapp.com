import importlib.util, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_spec = importlib.util.spec_from_file_location("build_i18n", os.path.join(ROOT, "i18n", "build_i18n.py"))
BUILD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BUILD)
LANG_DIRS = [BUILD.lang_prefix(l) for l in BUILD.LANGS]

def build():
    r = subprocess.run([sys.executable, "i18n/build_i18n.py"], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r

def test_app_pages_generated_all_langs():
    build()
    for slug in ["ice-2", "clipmenu-2", "yahoo-keykey-2", "spectacle-2"]:
        for lang in LANG_DIRS:
            p = os.path.join(ROOT, "docs", lang, slug, "index.html")
            assert os.path.exists(p), p

def test_app_page_has_sections_in_order():
    build()
    html = open(os.path.join(ROOT, "docs", "ice-2", "index.html")).read()
    order = ['id="demo"', 'id="changelog"', 'id="download"',
             'id="token"', 'id="support"', 'id="credit"']
    positions = [html.index(x) for x in order]
    assert positions == sorted(positions), positions

def test_sitemap_includes_ice_2():
    build()
    sm = open(os.path.join(ROOT, "docs", "sitemap.xml")).read()
    assert "https://www.dragonapp.com/ice-2/" in sm

def test_hub_lists_all_apps():
    build()
    html = open(os.path.join(ROOT, "docs", "index.html")).read()
    for slug in ["ice-2", "clipmenu-2", "yahoo-keykey-2"]:
        assert "/%s/" % slug in html

# The licences links and sitemap entries started life hand-edited into docs/, where the
# next build deleted them. These assert they are generated, so a build reproduces
# them instead — which is the only reason running this file is safe for them.
LICENSED = ["ice-2", "clipmenu-2", "yahoo-keykey-2", "spectacle-2"]
# dragon-sample-app has a notices page but no marketing page, so nothing on this site links
# it — its About pane does. It reaches the sitemap through STANDALONE_LICENSES_SLUGS instead
# of an i18n/apps/<slug>.json, which is the only path that does not imply a landing page.
UNMARKETED_LICENSED = ["dragon-sample-app"]

def test_licenses_link_in_every_locale_and_page_exists():
    build()
    for slug in LICENSED:
        assert os.path.exists(os.path.join(ROOT, "docs", slug, "licenses", "index.html")), slug
        for lang in LANG_DIRS:
            html = open(os.path.join(ROOT, "docs", lang, slug, "index.html")).read()
            assert '<a href="/%s/licenses/">' % slug in html, (slug, lang)

def test_unmarketed_notices_page_exists_without_an_app_page():
    build()
    for slug in UNMARKETED_LICENSED:
        assert os.path.exists(os.path.join(ROOT, "docs", slug, "licenses", "index.html")), slug
        # No app page to link it, and the build must not invent one.
        assert not os.path.exists(os.path.join(ROOT, "docs", slug, "index.html")), slug

def test_footer_license_link_matches_app_json():
    """Every locale's footer "License" href is the app's own license_url.

    The href was hardcoded as {{ APP_REPO }}/blob/main/LICENSE, which 404ed for spectacle-2 —
    its file was LICENSE.md then — on every one of its pages. license_url already held the right
    value for every app, because render_jsonld() has always used it for softwareLicense; the
    footer just wasn't reading it. Assert against the JSON rather than a literal so the next
    app whose licence is named anything else fails here instead of shipping a dead link.
    """
    build()
    for app in BUILD.load_apps():
        for lang in BUILD.app_languages(app):
            html = open(os.path.join(ROOT, "docs", BUILD.lang_prefix(lang), app["slug"], "index.html")).read()
            assert '<a href="%s">License</a>' % app["license_url"] in html, (app["slug"], lang)

def test_handfree_pages_and_distribution():
    build()
    for slug in ["handfree-macos", "handfree-ios"]:
        url = BUILD.app_url("en-US", slug)
        for lang in LANG_DIRS:
            hub = open(os.path.join(ROOT, "docs", lang, "index.html")).read()
            assert 'href="%s"' % url in hub
            if lang:
                assert not os.path.exists(os.path.join(ROOT, "docs", lang, slug, "index.html"))
        html = open(os.path.join(ROOT, "docs", slug, "index.html")).read()
        assert "/shared/i18n.js" not in html
        assert 'data-setlang' not in html
        assert 'src="/%s/screenshot.webp"' % slug in html
        assert 'href="%s"' % url in html
        assert "github.com/teddychan/" + slug not in html
        if slug == "handfree-macos":
            assert "brew install --cask teddychan/tap/handfree" in html
            assert "releases?q=handfree-macos" in html
            assert "/handfree-macos/appcast.xml" in html
        else:
            assert "internal TestFlight testing" in html
            assert "testflight.apple.com" not in html
            assert "apps.apple.com" not in html
            assert "downloadUrl" not in html

def test_sitemap_includes_licenses_pages():
    build()
    sm = open(os.path.join(ROOT, "docs", "sitemap.xml")).read()
    for slug in LICENSED + UNMARKETED_LICENSED:
        assert "https://www.dragonapp.com/%s/licenses/" % slug in sm, slug

def test_an_apps_own_language_count_overrides_the_shared_one():
    """promise_langs is shared, but not every app ships every site language.

    Yahoo! KeyKey 2 ships no Russian, so its pages keep the 7-language claim while
    the apps that do ship it say 8.
    """
    build()
    def chips(slug):
        html = open(os.path.join(ROOT, "docs", slug, "index.html")).read()
        return [c.split("<", 1)[0] for c in html.split('<span class="promise-chip">')[1:]]
    assert "7 languages" in chips("yahoo-keykey-2")
    assert "8 languages" not in chips("yahoo-keykey-2")
    for slug in ["clipmenu-2", "ice-2", "spectacle-2"]:
        assert "8 languages" in chips(slug), slug
