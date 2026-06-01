# PyPI Publish Checklist

TidyX publishes to PyPI as `tidyx-cli`. Users install it with:

```bash
pipx install tidyx-cli
```

The installed command remains:

```bash
tidyx
```

Do not store PyPI tokens in this repository.

1. Create or log in to a PyPI account.
2. Verify the account email address.
3. Enable 2FA if required by PyPI.
4. Create a PyPI API token.
5. Clean old build files:

   ```bash
   Remove-Item dist, build, *.egg-info -Recurse -Force -ErrorAction SilentlyContinue
   ```

6. Install build tools:

   ```bash
   python -m pip install --upgrade build twine
   ```

7. Build packages:

   ```bash
   python -m build
   ```

8. Check packages:

   ```bash
   python -m twine check dist/*
   ```

9. Upload packages:

   ```bash
   python -m twine upload dist/*
   ```

10. Test installation:

    ```bash
    pipx install tidyx-cli
    ```

11. Verify the CLI:

    ```bash
    tidyx --version
    tidyx --help
    ```

12. Create or confirm GitHub release/tag `v0.1.0`.
