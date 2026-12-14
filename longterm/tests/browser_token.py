# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Write a JS snippet that stores a fresh test-user token in sessionStorage (for the browser UI test).
The file lives in the scratch folder and is never printed."""
import json
import pathlib
import sys
import time

from lt_test_common import user_tokens

tok = user_tokens("analyst", "/procurement-lt/identity/webapp-client-id")
js = ("() => { sessionStorage.setItem('tok', " + json.dumps(json.dumps(
    {"access": tok["AccessToken"], "exp": int(time.time() * 1000) + tok["ExpiresIn"] * 1000})) + "); return 'ok'; }")
path = pathlib.Path(sys.argv[1])
path.write_text(js)
path.chmod(0o600)
print("wrote", path)
