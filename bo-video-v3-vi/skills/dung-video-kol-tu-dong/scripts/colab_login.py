# -*- coding: utf-8 -*-
"""Google sign-in for the Colab CLI in two steps, so it also works when an AI runs the commands (no terminal to type into).
Runs INSIDE the Colab CLI's own Python (it has google-auth-oauthlib and keyring); called by colab_eai.py.

  python colab_login.py start <state-file> <ui>        prints the sign-in link; keeps the one-time PKCE secret in <state-file>
  python colab_login.py finish <state-file> <code> <ui> exchanges the code Google shows for a token, saved by the keyring backend
  python colab_login.py ask <state-file> <ui>          start + read the code from the keyboard (when run in a real Terminal)
  python colab_login.py unassign <state-file> <endpoint> <ui>   release an orphan VM (see colab_eai.clean_up)
Same Google OAuth client and landing page as the Colab CLI itself (copy-paste flow, no local web server).
"""
import base64
import json
import os
import sys
import time
from importlib import resources

from google_auth_oauthlib.flow import InstalledAppFlow
from colab_cli import auth as A

UI = "vi"


def T(vi, en):
    return en if UI == "en" else vi


def client_config():
    p = os.path.expanduser("~/.colab-cli-oauth-config.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return json.loads(resources.files("colab_cli").joinpath("oauth_config.json").read_text())


def flow(verifier=None):
    f = InstalledAppFlow.from_client_config(client_config(), A.PUBLIC_SCOPES, code_verifier=verifier, autogenerate_code_verifier=verifier is None)
    f.redirect_uri = A.REMOTE_REDIRECT_URI
    return f


def start(state_file):
    f = flow()
    url, state = f.authorization_url(prompt="consent", token_usage="remote")
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(state_file, "w", encoding="utf-8") as fh:
        json.dump({"verifier": f.code_verifier, "state": state, "time": time.time()}, fh)
    try:
        os.chmod(state_file, 0o600)
    except Exception:
        pass
    return url


def email_of(creds):
    try:
        tok = getattr(creds, "id_token", None) or ""
        part = tok.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part)).get("email", "")
    except Exception:
        return ""


def finish(state_file, code):
    if not os.path.exists(state_file):
        sys.exit(T("LỖI: chưa có bước mở link. Chạy lại lệnh đăng nhập để lấy link mới.", "ERROR: the sign-in link step was not run. Run the sign-in command again to get a new link."))
    st = json.load(open(state_file, encoding="utf-8"))
    if time.time() - st.get("time", 0) > 1800:
        os.remove(state_file)
        sys.exit(T("LỖI: link đăng nhập đã quá 30 phút. Chạy lại lệnh đăng nhập để lấy link mới.", "ERROR: the sign-in link is older than 30 minutes. Run the sign-in command again for a new link."))
    f = flow(st["verifier"])
    code = code.strip().strip('"').strip("'")
    try:
        f.fetch_token(code=code)
    except Exception as e:
        sys.exit(T("LỖI: Google không nhận mã này (%s). Mã chỉ dùng được một lần và trong vài phút: chạy lại lệnh đăng nhập, mở link mới, chép đúng cả dãy mã." % type(e).__name__,
                   "ERROR: Google did not accept this code (%s). A code works once and only for a few minutes: run the sign-in command again, open the new link, copy the whole code." % type(e).__name__))
    A._save_token_to_keyring(f.credentials.to_json())
    os.remove(state_file)
    em = email_of(f.credentials)
    print(T("ĐÃ ĐĂNG NHẬP COLAB%s." % ((" bằng " + em) if em else ""), "SIGNED IN TO COLAB%s." % ((" as " + em) if em else "")))


def main():
    global UI
    cmd, state_file = sys.argv[1], sys.argv[2]
    UI = sys.argv[-1] if sys.argv[-1] in ("vi", "en") else "vi"
    if cmd in ("start", "ask"):
        url = start(state_file)
        print(T("Mở link này trong trình duyệt (bấm giữ Command rồi bấm vào link, hoặc chép link dán vào Chrome):",
                "Open this link in a browser (hold Command and click it, or copy it into Chrome):"))
        print("")
        print(url)
        print("")
        print(T("Chọn tài khoản Gmail, bấm Tiếp tục / Cho phép. Google hiện một dãy mã: bấm nút chép mã.",
                "Pick your Gmail account, click Continue / Allow. Google shows a code: click the copy button."))
        if cmd == "ask":
            code = input(T("Dán mã vào đây rồi bấm Enter: ", "Paste the code here and press Enter: "))
            finish(state_file, code)
    elif cmd == "finish":
        finish(state_file, sys.argv[3])
    elif cmd == "unassign":
        # release a VM the CLI no longer knows by name (an orphan: `colab new` cut off half way); same call the CLI uses for `stop`
        from colab_cli.common import state
        state.client.unassign(sys.argv[3])
        print("unassigned " + sys.argv[3])
    else:
        sys.exit("start | finish | ask")


if __name__ == "__main__":
    main()
