# Index publication — untested on hosted services

The package declares a console script and zero runtime dependencies. A wheel installs into an isolated pipx environment. `pipx install packdelta` becomes available once the package is published and the index resolves that release. For this alpha, the exact command is `pipx install packdelta==0.3.0a1`.

The public JSON APIs on PyPI and TestPyPI returned 404 for this name during preparation. That checks existing public releases only. Name reservation and publisher permissions are decided by each service.

Configure a pending publisher on **both** indexes for project `packdelta`, owner `Zynviro`, repository `packdelta`, filename `publish.yml`. Use the environment `testpypi` on TestPyPI and `pypi` on PyPI. Restrict both GitHub environments to the main branch. Configure a required human reviewer for production if available. Trigger only after the trial gate. One manual dispatch builds a wheel and sdist, runs tests, publishes to TestPyPI, downloads and compares the indexed wheel byte for byte, installs it, and promotes the same two artifacts to PyPI. A failed verification blocks production. If production alone fails, rerun the failed jobs of the same workflow run. Never replace an uploaded version with changed bytes.

[PyPA trusted publishing walkthrough](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/) · [TestPyPI publisher setup](https://test.pypi.org/manage/account/publishing/) · [PyPI publisher setup](https://pypi.org/manage/account/publishing/)

After production is visible, add this badge to the README:
`[![PyPI](https://img.shields.io/pypi/v/packdelta?include_prereleases)](https://pypi.org/project/packdelta/)`.
Replace the first-screen local install with the verified pipx install when ready.

Interview exercise: why download the wheel again? Comparing its bytes checks that the test index actually serves what will go to production. Why keep build and upload jobs separate? Only upload jobs need short-lived publishing credentials.
