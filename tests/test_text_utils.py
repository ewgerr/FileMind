from utils.text_utils import clean_text, make_description, word_count


def test_clean_text_removes_empty_and_page_numbers():
    src = "\n\nPage 1\nHello   world!!!\n\nстор. 2\n"
    cleaned = clean_text(src)
    assert "Page 1" not in cleaned
    assert "стор. 2" not in cleaned
    assert "Hello world!!!" in cleaned


def test_make_description_ellipsis():
    text = " ".join([f"w{i}" for i in range(60)])
    desc = make_description(text, min_words=30, max_words=50)
    assert desc.endswith("…")
    assert word_count(desc.replace("…", "")) == 50
