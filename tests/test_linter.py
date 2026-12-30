import pytest
from heeded import linter

def test_path_between_backtics() :
    text = """This is an example text with `~/some/path/`
        And also a `sample instruction`
        But not every line has a path.
        Its. Nice. To. Work on a project `build.py`"""
    paths_found = linter.paths_in(text=text)

    assert paths_found == [(1, "~/some/path/"),(2, "sample instruction"),(4, "build.py")]



