from pathlib import Path
from types import SimpleNamespace

import pytest

from noetic.gates.policy_gate import SecurityViolation
from noetic.knowledge.context import resolve_vault_path
from noetic.knowledge.stack import resolve_framework_path


def test_direct_private_note_is_rejected(tmp_path):
    private = tmp_path / 'private'
    private.mkdir()
    (private / 'secret.md').write_text('secret', encoding='utf-8')
    cfg = SimpleNamespace(vault=tmp_path, private_paths=['private'])
    with pytest.raises(SecurityViolation):
        resolve_vault_path(cfg, 'private/secret.md')


def test_framework_slug_cannot_escape_root(tmp_path):
    for slug in ('../secret', r'..\secret', '/absolute'):
        with pytest.raises(ValueError):
            resolve_framework_path(tmp_path, slug)
