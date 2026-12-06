# -*- coding: utf-8 -*-
"""Keyring backend that keeps the Colab CLI sign-in token in ONE file inside the pack's home (default ~/.edit-ai/colab/token.json),
instead of the system keychain / Credential Manager. Loaded by the Colab CLI through PYTHON_KEYRING_BACKEND=colab_keyfile.FileKeyring
(colab_eai.py sets that, plus EDIT_AI_COLAB_TOKEN = the file). The file is readable by your user only. Delete it to sign out.
"""
import json
import os
from pathlib import Path

from keyring.backend import KeyringBackend


class FileKeyring(KeyringBackend):
    priority = 1

    def _file(self):
        return Path(os.environ.get("EDIT_AI_COLAB_TOKEN") or (Path.home() / "colab-token.json"))

    def _read(self):
        f = self._file()
        if not f.exists():
            return {}
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def get_password(self, service, username):
        return self._read().get("%s/%s" % (service, username))

    def set_password(self, service, username, password):
        d = self._read()
        d["%s/%s" % (service, username)] = password
        f = self._file()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".tam")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        try:
            os.chmod(str(tmp), 0o600)
        except Exception:
            pass
        os.replace(str(tmp), str(f))

    def delete_password(self, service, username):
        d = self._read()
        d.pop("%s/%s" % (service, username), None)
        self._file().write_text(json.dumps(d), encoding="utf-8")
