# Release Checklist

Use this checklist before tagging a TidyX release. The PyPI distribution name is
`tidyx-cli`; the installed CLI command is `tidyx`.

1. Confirm the version in `tidyx/__init__.py` and `pyproject.toml`.
2. Run tests:

   ```bash
   python -m pytest
   ```

3. Run ruff lint:

   ```bash
   python -m ruff check .
   ```

4. Run ruff format check:

   ```bash
   python -m ruff format --check .
   ```

5. Verify editable install:

   ```bash
   python -m pip install -e .
   ```

6. Test the version command:

   ```bash
   tidyx --version
   tidyx --help
   ```

7. Create a demo folder:

   ```bash
   python examples/create-demo-folder.py
   ```

8. Test major CLI commands on the demo folder:

   ```bash
   tidyx scan <demo-path>
   tidyx clean <demo-path> --dry-run
   tidyx rename <demo-path> --dry-run
   tidyx duplicates <demo-path>
   tidyx report <demo-path>
   ```

9. Update `CHANGELOG.md`.
10. Commit changes.
11. Create the release tag:

    ```bash
    git tag v0.1.0
    ```

12. Push the tag:

    ```bash
    git push origin v0.1.0
    ```

13. Create the GitHub release from the tag.
14. Follow `docs/pypi-publish-checklist.md` when publishing to PyPI.
