# Releases

The package version is defined in `pyproject.toml`. Update it and
`CHANGELOG.md` together before creating a release.

## Create a release

1. Merge all intended changes into `main`.
2. Update the version in `pyproject.toml` using Semantic Versioning.
3. Add a matching entry to `CHANGELOG.md`.
4. Create and push a tag matching the version, for example:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The Release workflow verifies the tag, builds wheel and source distributions,
runs `twine check`, uploads the files as workflow artifacts and attaches them
to a GitHub Release.

The workflow does not publish to PyPI. Publishing can be added later with
trusted publishing after the package metadata, ownership and release process
have been validated.
