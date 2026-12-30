"""Build and install the real local CLI distribution, not just its source module."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'mq-mcp'


@pytest.fixture(scope='module')
def distribution(tmp_path_factory):
    if shutil.which('uv') is None:
        pytest.skip('uv is required for packaging verification')
    directory = tmp_path_factory.mktemp('cli-package')
    result = subprocess.run(
        ['uv', 'build', '--wheel', '--sdist', str(APP), '--out-dir', str(directory / 'dist')],
        capture_output=True, text=True, timeout=180, check=False,
    )
    assert result.returncode == 0, result.stderr
    wheel = next((directory / 'dist').glob('*.whl'))
    site = directory / 'site'
    install = subprocess.run(
        ['uv', 'pip', 'install', '--no-deps', '--target', str(site), str(wheel)],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert install.returncode == 0, install.stderr
    return directory, site, wheel


def command(distribution, args, *, home=None):
    directory, site, _ = distribution
    env = {k: v for k, v in os.environ.items() if k not in {'MQ_MCP_HOME', 'PYTHONPATH'}}
    if home is not None:
        env['MQ_MCP_HOME'] = str(home)
    code = ('import sys; sys.path.insert(0, sys.argv.pop(1)); '
            'import main; raise SystemExit(main.main())')
    return subprocess.run([sys.executable, '-I', '-c', code, str(site), *args],
                          cwd=directory, env=env, capture_output=True, text=True,
                          timeout=20, check=False)


def test_wheel_and_sdist_contain_the_explicit_cli(distribution):
    directory, _, wheel = distribution
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        assert 'main.py' in names and 'codegraph_health.py' in names
        assert not any(n.startswith(('runtime/', 'providers/', 'release_gate/')) for n in names)
    with tarfile.open(next((directory / 'dist').glob('*.tar.gz'))) as archive:
        assert any(n.endswith('/README.md') for n in archive.getnames())


def test_installed_version_without_checkout(distribution):
    result = command(distribution, ['version'])
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (ROOT / 'VERSION').read_text().strip()


def test_installed_cli_uses_explicit_checkout_from_foreign_cwd(distribution):
    result = command(distribution, ['health', '--json'], home=ROOT)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data['status'] == 'ok'
    assert Path(data['repo_root']).resolve() == ROOT.resolve()
    assert data['tool_count'] >= 100


def test_installed_cli_uses_local_install_provenance(distribution):
    _, site, _ = distribution
    metadata = next(site.glob('mq_mcp-*.dist-info')) / 'direct_url.json'
    previous = metadata.read_text()
    try:
        metadata.write_text(json.dumps({'url': APP.as_uri(), 'dir_info': {}}))
        result = command(distribution, ['health', '--json'])
        assert result.returncode == 0, result.stderr
        assert Path(json.loads(result.stdout)['repo_root']).resolve() == ROOT.resolve()
    finally:
        metadata.write_text(previous)


def test_invalid_explicit_checkout_never_falls_back(distribution):
    directory, _, _ = distribution
    result = command(distribution, ['health', '--json'], home=directory / 'missing')
    assert result.returncode == 2
    assert 'MQ_MCP_HOME' in result.stderr


def test_source_archive_installs_and_runs(distribution):
    directory, _, _ = distribution
    site = directory / 'sdist-site'
    archive = next((directory / 'dist').glob('*.tar.gz'))
    result = subprocess.run(
        ['uv', 'pip', 'install', '--no-deps', '--target', str(site), str(archive)],
        capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stderr
    installed = command((directory, site, None), ['health', '--json'], home=ROOT)
    assert installed.returncode == 0, installed.stderr
    assert json.loads(installed.stdout)['status'] == 'ok'
