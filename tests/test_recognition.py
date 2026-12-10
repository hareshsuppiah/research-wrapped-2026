"""Paper pages from many fields and countries are recognised; everyday pages are not.

The positive cases come from the field simulation (validation/fields.py): the
kinds of pages OpenAlex lists as where papers in each field live.
"""

import pytest

import harvest
from harvest import clean_title, extract


@pytest.mark.parametrize("url, hit", [
    # identifiers written in a site's own form
    ("https://www.biorxiv.org/content/10.1101/2020.03.22.002386v3.full",
     ("www.biorxiv.org", "doi", "10.1101/2020.03.22.002386")),
    ("https://elifesciences.org/articles/83545", ("elifesciences.org", "doi", "10.7554/elife.83545")),
    ("https://www.nber.org/papers/w31161", ("www.nber.org", "doi", "10.3386/w31161")),
    ("https://aclanthology.org/2023.acl-long.1/", ("aclanthology.org", "doi", "10.18653/v1/2023.acl-long.1")),
    ("https://pubs.rsc.org/en/content/articlelanding/2019/sc/c9sc01234a",
     ("pubs.rsc.org", "doi", "10.1039/c9sc01234a")),
    ("https://europepmc.org/article/MED/31234567", ("europepmc.org", "pmid", "31234567")),
    ("https://europepmc.org/article/PMC/PMC8005924", ("europepmc.org", "pmcid", "PMC8005924")),
    ("https://www.ncbi.nlm.nih.gov/pubmed/31234567", ("www.ncbi.nlm.nih.gov", "pmid", "31234567")),
    ("https://arxiv.org/abs/hep-th/9711200", ("arxiv.org", "doi", "10.48550/arxiv.hep-th/9711200")),
    ("https://www.cell.com/cell/fulltext/S0092-8674(06)00976-7",
     ("www.cell.com", "pii", "S0092867406009767")),
    # no ID in the URL: looked up by the tab title
    ("https://www.jstor.org/stable/1914185", ("www.jstor.org", "title", "")),
    ("https://ieeexplore.ieee.org/document/7780459", ("ieeexplore.ieee.org", "title", "")),
    ("https://muse.jhu.edu/article/912345", ("muse.jhu.edu", "title", "")),
    ("https://openreview.net/forum?id=YicbFdNTTy", ("openreview.net", "title", "")),
    ("https://openreview.net/pdf?id=YicbFdNTTy", ("openreview.net", "title", "")),
    ("https://hdl.handle.net/10871/12345", ("hdl.handle.net", "title", "")),
    ("https://hal.science/hal-01234567", ("hal.science", "title", "")),
    ("https://www.scielo.br/j/rsp/a/kVz7fQ9pT/?lang=en", ("www.scielo.br", "title", "")),
    ("https://cyberleninka.ru/article/n/vliyanie-sna", ("cyberleninka.ru", "title", "")),
    ("https://www.jstage.jst.go.jp/article/jpfsm/12/1/12_1/_article", ("www.jstage.jst.go.jp", "title", "")),
    ("https://ci.nii.ac.jp/naid/110009876543", ("ci.nii.ac.jp", "title", "")),
    ("https://www.dovepress.com/sleep-and-recovery-peer-reviewed-fulltext-article-NSS",
     ("www.dovepress.com", "title", "")),
    # Open Journal Systems on a journal's own domain
    ("https://revistas.ucm.es/index.php/RCED/article/view/71234", ("revistas.ucm.es", "title", "")),
    ("https://ojs.example-society.org/index.php/jhs/article/download/512/430",
     ("ojs.example-society.org", "title", "")),
    # university repository
    ("https://repository.example.ac.uk/handle/123456789/4567", ("repository.example.ac.uk", "title", "")),
])
def test_recognised(url, hit):
    assert extract(url) == hit


@pytest.mark.parametrize("url", [
    "https://www.nytimes.com/2026/03/01/science/sleep-study.html",
    "https://en.wikipedia.org/wiki/Circadian_rhythm",
    "https://www.bbc.com/news/articles/c4g0l7e1x2zo",
    "https://www.example.edu/news/2026/03/new-study-on-sleep",
    "https://www.example.edu/about/leadership",
    "https://www.example.edu/courses/master-of-science",
    "https://learn.example.edu/d2l/le/content/12345/viewContent/67890/View",
    "https://canvas.example.edu/courses/123/files/456/download",
    "https://lms.example.ac.uk/mod/resource/view.php?id=123",
    "https://mail.example.edu/owa/",
    "https://library.example.edu/",
    "https://www.frontiersin.org/journals/physiology/articles",
    "https://journals.sagepub.com/toc/jsma/current",
    "https://www.mdpi.com/journal/nutrients",
    "https://www.nature.com/nature/volumes/600/issues/7890",
    "https://www.researchgate.net/profile/Jane-Doe",
    "https://github.com/someone/some-repo",
    "https://www.amazon.com/dp/B0123ABCDE",
    "https://www.linkedin.com/feed/",
    "https://docs.google.com/document/d/abc/edit",
    "https://www.google.com/search?q=sleep+and+recovery",
])
def test_everyday_pages_ignored(url):
    assert extract(url) is None


@pytest.mark.parametrize("tab, title", [
    ("Econometrica on JSTOR", "Econometrica"),
    ("Deep Residual Learning for Image Recognition | IEEE Conference Publication | IEEE Xplore",
     "Deep Residual Learning for Image Recognition"),
])
def test_more_tab_titles(tab, title):
    assert clean_title(tab) == title


@pytest.mark.parametrize("url", [
    "https://ideas.repec.org/p/wpa/wuwpfi/0503025.html",
    "https://econpapers.repec.org/RePEc:rpo:ripoec:v:94:y:2004:i:2:p:129-186",
    "https://zbmath.org/6874239",
    "https://inspirehep.net/literature/1234567",
    "https://osf.io/nj762",
    "https://osf.io/preprints/psyarxiv/abc12",
    "https://ui.adsabs.harvard.edu/abs/2020ApJ...900..100S/abstract",
    "https://cds.cern.ch/record/2637080",
    "https://dergipark.org.tr/en/download/article-file/4626554",
    "https://digitalcommons.pepperdine.edu/faculty_pubs/237",
    "https://eprints.whiterose.ac.uk/12345/",
    "https://shs.hal.science/halshs-03091270",
    "https://www.kci.go.kr/kciportal/ci/sereArticleSearch/ciSereArtiView.kci?sereArticleSearchBean.artiId=ART001365674",
    "https://www.mathnet.ru/php/getFT.phtml?jrnid=sjim&paperid=1272",
    "https://jglobal.jst.go.jp/detail?JGLOBAL_ID=201702220242208565",
    "http://id.nii.ac.jp/1578/00002032/",
    "https://publications.hse.ru/chapters/108916217",
])
def test_field_platforms(url):
    assert extract(url) is not None


@pytest.mark.parametrize("title, ok", [
    ("Deep Residual Learning for Image Recognition", True),
    ("HOMOFOBIA", False),                       # one word: too vague to look up
    ("PROSPERO", False),
    ("A short one", False),                     # three words but under 25 characters
    ("略谈《公司法》中财务会计制度规定的修订", True),   # Chinese: no spaces between words
    ("圧縮センシングを用いたフェーズドアレイレーダ", True),  # Japanese
    ("ปัจจัยทำนายพฤติกรรมการทำงาน", True),          # Thai
    ("中国", False),
])
def test_lookup_title(title, ok):
    assert harvest.lookup_title(title) is ok


def test_title_pages_need_a_usable_title():
    rules = harvest.Rules()
    from datetime import datetime, timezone
    now = datetime(2026, 5, 1, tzinfo=timezone.utc)
    url = "https://www.jstor.org/stable/1914185"
    assert harvest.event("t", now, url, "Econometrica", 0, rules) is None
    assert harvest.event("t", now, url, "Some Recent Developments in Econometrics on JSTOR", 0, rules)
