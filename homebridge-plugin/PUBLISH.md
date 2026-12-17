# Publishing homebridge-ambientika to npm

The package is published by the workflow [`publish-npm.yml`](../.github/workflows/publish-npm.yml)
(npm Trusted Publishing, no token needed). It runs when a tag `homebridge-v<version>` is pushed.

1. Set the new version in `homebridge-plugin/package.json` (patch = fix, minor = new function).
2. Run the tests: `cd homebridge-plugin && npm install && npm test`.
3. Commit and push to `main`.
4. Push the tag, for example:

   ```bash
   git tag homebridge-v1.1.0
   git push origin homebridge-v1.1.0
   ```

The workflow skips a version that is already on npm. The package then appears at
<https://www.npmjs.com/package/homebridge-ambientika>.

The published package contains `src/`, `config.schema.json`, `README.md` and `LICENSE`.
