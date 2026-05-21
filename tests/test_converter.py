from pofish.converter import convert_line, convert_text


def test_shebang_rewrite():
    assert convert_line("#!/bin/bash\n") == "#!/usr/bin/env fish\n"
    assert convert_line("#!/usr/bin/env sh\n") == "#!/usr/bin/env fish\n"


def test_comment_untouched():
    assert convert_line("# hello $(world)\n") == "# hello $(world)\n"


def test_export():
    assert convert_line("export FOO=bar\n") == "set -x FOO bar\n"


def test_local():
    assert convert_line("    local x=1\n") == "    set -l x 1\n"


def test_plain_assignment():
    assert convert_line("PATH=/usr/bin\n") == "set PATH /usr/bin\n"


def test_command_substitution():
    assert convert_line('echo "$(date)"\n') == 'echo "(date)"\n'
    assert convert_line("echo `date`\n") == "echo (date)\n"


def test_test_brackets():
    assert convert_line("if [ -f foo ]; then\n") == "if test -f foo\n"


def test_block_terminators():
    assert convert_line("fi\n") == "end\n"
    assert convert_line("    done\n") == "    end\n"
    assert convert_line("esac\n") == "end\n"


def test_elif():
    assert convert_line("elif [ -d x ]; then\n") == "else if test -d x\n"


def test_function_kw():
    assert convert_line("function foo() {\n") == "function foo\n"


def test_function_bare():
    assert convert_line("foo() {\n") == "function foo\n"


def test_close_brace():
    assert convert_line("}\n") == "end\n"


def test_and_or():
    assert convert_line("a && b || c\n") == "a; and b; or c\n"


def test_full_script_roundtrip():
    src = (
        "#!/bin/bash\n"
        "export FOO=bar\n"
        "greet() {\n"
        '  echo "hi $1"\n'
        "}\n"
        "if [ -n \"$FOO\" ]; then\n"
        "  greet world\n"
        "fi\n"
    )
    out = convert_text(src)
    assert "#!/usr/bin/env fish" in out
    assert "set -x FOO bar" in out
    assert "function greet" in out
    assert "if test -n" in out
    assert out.count("end") == 2
