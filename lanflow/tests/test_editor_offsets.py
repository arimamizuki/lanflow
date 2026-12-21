from pathlib import Path

from lanflow.formatter import format_file, format_source
from lanflow.lsp import LspServer
import pytest


URI = "file:///test.lf"


def request(srv, name, **params):
    doc = params.pop("doc", {})
    return srv.handle_message(dict(jsonrpc="2.0", id=7, method="textDocument/"+name,
        params=dict(textDocument=dict(uri=URI, **doc), **params)))


def units(s):
    return len(s.encode("utf-16-le"))//2


def test_utf16_navigation_and_symbol_name():
    server = LspServer()
    line = 'fn main() -> Int32 { let x="🌻🌻" return f() }'
    text = 'fn f() -> Int32 { return 42 }\n'+line
    assert not request(server,"didOpen",doc=dict(text=text,version=1))[0]["params"]["diagnostics"]
    pos = dict(line=1,character=units(line[:line.rindex("f(")]))
    result = request(server,"definition",position=pos)[0]["result"]
    assert result["range"] == dict(start=dict(line=0,character=3),end=dict(line=0,character=4))
    assert "fn f(" in request(server,"hover",position=pos)[0]["result"]["contents"]["value"]
    assert request(server,"documentSymbol")[0]["result"][0]["selectionRange"] == result["range"]


@pytest.mark.parametrize("suffix",["","\n","\r\n"])
def test_format_range_and_indent(suffix):
    server = LspServer()
    line='fn main()->Int32{let msg="🌻" return 42}'
    request(server,"didOpen",doc=dict(text=line+suffix))
    edit, = request(server,"formatting",options={"tabSize":2,"insertSpaces":True})[0]["result"]
    expected = dict(line=1,character=0) if suffix else dict(line=0,character=units(line))
    assert edit["range"]["end"]==expected
    assert "\n  return 42" in edit["newText"]
    assert ("\r\n" in edit["newText"]) == (suffix=="\r\n")


def test_versioned_diagnostics_and_close():
    server = LspServer()
    line='fn main() -> Int32 { let x="🌻" return missing }'
    opened = request(server,"didOpen",doc=dict(text=line,version=2))[0]["params"]
    assert opened["version"] == 2
    d, = opened["diagnostics"]
    assert d["range"]["start"]["character"]==units(line[:line.index("missing")])
    assert not request(server,"didChange",doc=dict(version=1),contentChanges=[dict(text="")])
    assert server.docs[URI].text == line
    fixed = request(server,"didChange",doc=dict(version=3),contentChanges=[dict(text=line.replace("missing","42"))])
    assert fixed[0]["params"] == dict(uri=URI,version=3,diagnostics=[])
    assert request(server,"didClose")[0]["params"]==dict(uri=URI,diagnostics=[])
    assert URI not in server.docs


@pytest.mark.parametrize("ending",[b"\n",b"\r\n"])
def test_format_file_preserves_encoding_and_newline(tmp_path,ending):
    path=tmp_path/"demo.lf"
    path.write_bytes(b"\xef\xbb\xbffn main()->Int32{return 42}"+ending)
    assert format_file(path,write=True)[1]
    data=path.read_bytes()
    assert data.startswith(b"\xef\xbb\xbf")
    assert data.split(ending)[1]==b"    return 42"
    assert not format_file(path,write=True)[1]
    assert path.read_bytes()==data


def test_format_import_and_alias():
    source = "module demo\nimport events\nimport util.io as local\nfn main()->Int32{return 0}\n"
    formatted = format_source(source)
    assert formatted.startswith("module demo\nimport events\nimport util.io as local\n")
    assert format_source(formatted)==formatted


@pytest.mark.parametrize("path", sorted((Path(__file__).resolve().parents[1]/"examples").rglob("*.lf")),
                         ids=lambda p:p.name)
def test_bundled_example_formatting(path):
    formatted = format_source(path.read_text(encoding="utf8"))
    assert format_source(formatted)==formatted
