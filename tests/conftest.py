from __future__ import annotations

import os

os.environ["OMNIPITCH_ENV"] = "test"
os.environ["OMNIPITCH_DATABASE_URL"] = "sqlite://"
os.environ["OMNIPITCH_AUTO_CREATE_SCHEMA"] = "true"
os.environ["OMNIPITCH_SEED_SYNTHETIC_FIXTURE"] = "true"
os.environ["OMNIPITCH_TRUSTED_AUTH_PROXY"] = "false"
