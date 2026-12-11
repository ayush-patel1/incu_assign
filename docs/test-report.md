# Eventra verification

Run on 11 December 2026 with Python 3.12.16, pytest 9.2.0, Node 24.24.0 and Chromium via Playwright. Reproduction commands are in the [README](../README.md).

## API and persistence

A fresh disk database was used per test. Statement coverage covers the three runtime modules below. It excludes the management CLI, client, browser runner and tests. Two dependency warnings concerned the AnyIO pytest plugin and Starlette's httpx test client.

```text
test_api.py::test_auth PASSED                                            [  7%]
test_api.py::test_catalog PASSED                                         [ 15%]
test_api.py::test_booking PASSED                                         [ 23%]
test_api.py::test_past PASSED                                            [ 30%]
test_api.py::test_race PASSED                                            [ 38%]
test_api.py::test_persistence PASSED                                     [ 46%]
test_api.py::test_admin_permissions PASSED                               [ 53%]
test_api.py::test_invalid_inputs PASSED                                  [ 61%]
test_api.py::test_concurrent_cancel PASSED                               [ 69%]
test_api.py::test_stale_admin_form PASSED                                [ 76%]
test_api.py::test_reject_short_secret PASSED                             [ 84%]
test_api.py::test_utf8_password_byte_limit PASSED                        [ 92%]
test_api.py::test_reject_non_bearer_credentials PASSED                   [100%]
Name         Stmts   Miss  Cover   Missing
app.py         132      0   100%
models.py       18      0   100%
storage.py      24      0   100%
TOTAL          174      0   100%
======================= 13 passed, 2 warnings in 13.07s ========================
```

Six requests competed for three seats. Three succeeded. Three simultaneous cancellations of one reservation returned one success and two conflicts. A new application instance read the original booking and sold-out inventory from disk.

## Browser and build

- **Passed** — the hero video advanced in Chromium, a new account signed in, booked a seat and cancelled it. The 390 × 844 navigation opened discovery without horizontal page overflow.
- **Passed** — the operator command promoted the account. After login the admin created a show, filtered the list, added three seats, edited the title and deleted the show.
- **Passed** — npm ci in a clean directory, TypeScript checking and a Vite production build.

These checks ran locally. They do not cover a hosted deployment, other browser engines or a sustained load test.
