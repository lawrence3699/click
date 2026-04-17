import pytest

import click


def test_version_option_detects_distribution_name(monkeypatch, runner):
    import importlib.metadata

    def fake_version(name):
        if name == "examplepkg":
            raise importlib.metadata.PackageNotFoundError(name)

        if name == "example-pkg":
            return "1.2.3"

        raise AssertionError(name)

    monkeypatch.setattr(importlib.metadata, "version", fake_version)
    monkeypatch.setattr(
        importlib.metadata,
        "packages_distributions",
        lambda: {"examplepkg": ["example-pkg"]},
    )

    namespace = {"click": click, "__name__": "examplepkg.cli"}
    exec(
        """
@click.command()
@click.version_option()
def cli():
    pass
""",
        namespace,
    )

    result = runner.invoke(namespace["cli"], ["--version"])
    assert result.exception is None
    assert result.output == "cli, version 1.2.3\n"


def test_version_option_avoids_metadata_lookup_during_normal_command_run(
    monkeypatch, runner
):
    import importlib.metadata

    monkeypatch.setattr(
        importlib.metadata,
        "version",
        lambda _: pytest.fail("version lookup should not run"),
    )
    monkeypatch.setattr(
        importlib.metadata,
        "packages_distributions",
        lambda: pytest.fail("distribution lookup should not run"),
    )

    namespace = {"click": click, "__name__": "examplepkg.cli"}
    exec(
        """
@click.command()
@click.version_option()
def cli():
    click.echo("ok")
""",
        namespace,
    )

    result = runner.invoke(namespace["cli"])
    assert result.exception is None
    assert result.output == "ok\n"


def test_version_option_requires_explicit_package_name_for_ambiguous_distributions(
    monkeypatch, runner
):
    import importlib.metadata

    def fake_version(name):
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", fake_version)
    monkeypatch.setattr(
        importlib.metadata,
        "packages_distributions",
        lambda: {"examplepkg": ["example-pkg", "example-pkg-stubs"]},
    )

    namespace = {"click": click, "__name__": "examplepkg.cli"}
    exec(
        """
@click.command()
@click.version_option()
def cli():
    pass
""",
        namespace,
    )

    result = runner.invoke(namespace["cli"], ["--version"])
    assert isinstance(result.exception, RuntimeError)
    assert (
        str(result.exception)
        == "'examplepkg' is not installed. Try passing 'package_name' instead."
    )


def test_command_no_parens(runner):
    @click.command
    def cli():
        click.echo("hello")

    result = runner.invoke(cli)
    assert result.exception is None
    assert result.output == "hello\n"


def test_custom_command_no_parens(runner):
    class CustomCommand(click.Command):
        pass

    class CustomGroup(click.Group):
        command_class = CustomCommand

    @click.group(cls=CustomGroup)
    def grp():
        pass

    @grp.command
    def cli():
        click.echo("hello custom command class")

    result = runner.invoke(cli)
    assert result.exception is None
    assert result.output == "hello custom command class\n"


def test_group_no_parens(runner):
    @click.group
    def grp():
        click.echo("grp1")

    @grp.command
    def cmd1():
        click.echo("cmd1")

    @grp.group
    def grp2():
        click.echo("grp2")

    @grp2.command
    def cmd2():
        click.echo("cmd2")

    result = runner.invoke(grp, ["cmd1"])
    assert result.exception is None
    assert result.output == "grp1\ncmd1\n"

    result = runner.invoke(grp, ["grp2", "cmd2"])
    assert result.exception is None
    assert result.output == "grp1\ngrp2\ncmd2\n"


def test_params_argument(runner):
    opt = click.Argument(["a"])

    @click.command(params=[opt])
    @click.argument("b")
    def cli(a, b):
        click.echo(f"{a} {b}")

    assert cli.params[0].name == "a"
    assert cli.params[1].name == "b"
    result = runner.invoke(cli, ["1", "2"])
    assert result.output == "1 2\n"


@pytest.mark.parametrize(
    "name",
    [
        "init_data",
        "init_data_command",
        "init_data_cmd",
        "init_data_group",
        "init_data_grp",
    ],
)
def test_generate_name(name: str) -> None:
    def f():
        pass

    f.__name__ = name
    f = click.command(f)
    assert f.name == "init-data"
