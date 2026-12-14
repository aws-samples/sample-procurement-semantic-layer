# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Ask the deployed web app one question as the test analyst and print the full answer."""
import sys

from lt_test_common import param, user_tokens
from test_web import ask

token = user_tokens("analyst", "/procurement-lt/identity/webapp-client-id")["AccessToken"]
status, data = ask(param("/procurement-lt/web/url"), token, sys.argv[1])
print(status, data.get("status"), data.get("tool_calls"))
print(data.get("answer"))
