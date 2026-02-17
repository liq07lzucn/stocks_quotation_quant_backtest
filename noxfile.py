import nox


@nox.session(reuse_venv=True)
def tests(session):
    session.install("pytest")
    session.install("easyquotation")
    session.install("pymysql")
    session.run("pytest")


@nox.session(reuse_venv=True)
def lint(session):
    session.install("flake8")
    session.install("flake8-import-order")

    session.run(
        "flake8",
        "--config",
        ".flake8",
        "--import-order-style",
        "pep8",
        "--exclude",
        ".tox,.venv,.nox",
    )
