from adal.cli import main


def test_check_stub_runs():
    code = main(["check", "--listings", "l", "--registry", "r", "--prices", "p", "--out", "o"])
    assert code == 0
