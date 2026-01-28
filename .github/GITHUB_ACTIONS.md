# GitHub Actions - Docker Build & Push

This repository includes GitHub Actions workflows to automatically build and push the Docker image to GitHub Container Registry (GHCR).

## Workflows

### 1. Build and Push (`docker-build.yml`)

**Triggers:**
- Push to `main`/`master` branch
- New tags matching `v*.*.*` (e.g., `v1.0.0`)
- Pull requests (build only, no push)
- Manual dispatch

**What it does:**
- Builds Docker image for `linux/amd64` and `linux/arm64`
- Pushes to `ghcr.io/<username>/<repo>`
- Creates multiple tags:
  - `latest` (for main branch)
  - Branch name (e.g., `main`)
  - Git SHA (e.g., `main-abc1234`)
  - Semantic version tags (e.g., `1.0.0`, `1.0`, `1`)
- Uses layer caching for faster builds
- Generates build provenance attestation

### 2. Weekly Rebuild (`docker-weekly.yml`)

**Triggers:**
- Scheduled: Every Monday at 2 AM UTC
- Manual dispatch

**What it does:**
- Rebuilds image from scratch (no cache)
- Pulls latest base image updates
- Pushes with `latest` and `weekly-YYYY-MM-DD` tags
- Ensures security patches are included

## Setup

### 1. Enable GitHub Container Registry

GHCR is automatically enabled for all GitHub repositories. No setup needed!

### 2. Repository Permissions

The workflows use `GITHUB_TOKEN` which is automatically provided. Ensure the workflow has package write permissions:

1. Go to repository **Settings** → **Actions** → **General**
2. Scroll to **Workflow permissions**
3. Select **Read and write permissions**
4. Check **Allow GitHub Actions to create and approve pull requests**
5. Click **Save**

### 3. Package Visibility (Optional)

After the first build, set package visibility:

1. Go to your profile → **Packages**
2. Find `gmail-stats` package
3. Click **Package settings**
4. Change visibility to **Public** (if desired)
5. Optionally link to repository

## Usage

### Pull the Image

```bash
# Latest version
docker pull ghcr.io/<username>/gmail-stats:latest

# Specific version
docker pull ghcr.io/<username>/gmail-stats:v1.0.0

# Specific architecture
docker pull --platform linux/amd64 ghcr.io/<username>/gmail-stats:latest
docker pull --platform linux/arm64 ghcr.io/<username>/gmail-stats:latest
```

### Update docker-compose.yml

Replace the build directive with the image:

```yaml
services:
  gmail-scraper:
    # Instead of:
    # build: .
    
    # Use:
    image: ghcr.io/<username>/gmail-stats:latest
    
    # Or specific version:
    # image: ghcr.io/<username>/gmail-stats:v1.0.0
```

### Authentication (for private images)

If your package is private:

```bash
# Login to GHCR
echo $GITHUB_TOKEN | docker login ghcr.io -u <username> --password-stdin

# Or create a personal access token with read:packages scope
echo $PAT | docker login ghcr.io -u <username> --password-stdin
```

## Versioning

### Create a Release

To build a versioned image:

```bash
# Tag the release
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

This creates images with tags:
- `v1.0.0`
- `1.0.0`
- `1.0`
- `1`
- `latest`

### Semantic Versioning

Follow [Semantic Versioning](https://semver.org/):
- **v1.0.0** - Major.Minor.Patch
- **v1.1.0** - New features (backward compatible)
- **v1.0.1** - Bug fixes
- **v2.0.0** - Breaking changes

## Tags Explained

| Tag | Description | Example |
|-----|-------------|---------|
| `latest` | Most recent build from main branch | `latest` |
| `v1.0.0` | Exact version tag | `v1.0.0` |
| `1.0` | Major.Minor (auto-updates patch) | `1.0` |
| `1` | Major version (auto-updates minor/patch) | `1` |
| `main` | Latest from main branch | `main` |
| `main-abc1234` | Specific commit SHA | `main-abc1234` |
| `pr-123` | Pull request number | `pr-123` |
| `weekly-2026-01-27` | Weekly rebuild | `weekly-2026-01-27` |

## Multi-Architecture Support

Images are built for both AMD64 and ARM64:

**Supported platforms:**
- `linux/amd64` - Standard x86_64 (Intel/AMD)
- `linux/arm64` - ARM 64-bit (Apple Silicon, AWS Graviton, Raspberry Pi 4+)

Docker automatically pulls the correct architecture for your platform.

## Caching

The workflows use GitHub Actions cache to speed up builds:
- Base layers are cached between builds
- Significantly faster subsequent builds
- Cache is automatically managed

## Security

### Dependabot (Optional)

Enable Dependabot to keep dependencies updated:

Create `.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: "docker"
    directory: "/"
    schedule:
      interval: "weekly"
  
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
  
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
```

### Vulnerability Scanning

Add Trivy scanning to workflow:

```yaml
- name: Run Trivy vulnerability scanner
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:latest
    format: 'sarif'
    output: 'trivy-results.sarif'

- name: Upload Trivy results to GitHub Security
  uses: github/codeql-action/upload-sarif@v2
  with:
    sarif_file: 'trivy-results.sarif'
```

## Manual Workflow Dispatch

Trigger builds manually:

1. Go to **Actions** tab
2. Select **Build and Push Docker Image**
3. Click **Run workflow**
4. Select branch
5. Click **Run workflow** button

## Monitoring

### View Builds

- Go to **Actions** tab
- Click on a workflow run
- View build logs and status

### View Packages

- Go to repository main page
- Look for **Packages** in the right sidebar
- Or visit: `https://github.com/<username>?tab=packages`

### Check Image Details

```bash
# Inspect image
docker inspect ghcr.io/<username>/gmail-stats:latest

# View layers
docker history ghcr.io/<username>/gmail-stats:latest

# Check size
docker images ghcr.io/<username>/gmail-stats
```

## Troubleshooting

### Permission Denied

**Error:** `denied: permission_denied`

**Solution:**
1. Check workflow permissions in repository settings
2. Ensure `GITHUB_TOKEN` has write access
3. Verify package isn't in a different account/org

### Build Fails

**Check:**
1. View workflow logs in Actions tab
2. Verify Dockerfile syntax
3. Check for missing dependencies in requirements.txt
4. Test build locally: `docker build -t test .`

### Image Not Found

**Error:** `manifest unknown`

**Solution:**
1. Wait for workflow to complete
2. Check Actions tab for build status
3. Verify package name matches repository
4. Ensure you're authenticated if package is private

### Rate Limits

GitHub Actions has usage limits:
- **Free**: 2,000 minutes/month
- **Pro**: 3,000 minutes/month
- **Enterprise**: 50,000 minutes/month

Docker builds typically take 2-5 minutes.

## Best Practices

1. **Use Semantic Versioning** - Tag releases properly
2. **Pin to Specific Versions** - In production, use `v1.0.0` not `latest`
3. **Test Before Releasing** - Build and test locally first
4. **Keep Base Images Updated** - Weekly rebuild handles this
5. **Monitor Build Times** - Optimize Dockerfile if builds are slow
6. **Use Multi-stage Builds** - If needed to reduce image size
7. **Document Changes** - Update CHANGELOG.md with each release

## Example: Complete Release Process

```bash
# 1. Make changes and commit
git add .
git commit -m "Add feature X"

# 2. Test locally
docker build -t gmail-stats:test .
docker run --rm gmail-stats:test python main.py --help

# 3. Push to main (triggers build)
git push origin main

# 4. Create release tag
git tag -a v1.1.0 -m "Release v1.1.0: Add feature X"
git push origin v1.1.0

# 5. Wait for GitHub Actions to complete

# 6. Verify image
docker pull ghcr.io/<username>/gmail-stats:v1.1.0
docker run --rm ghcr.io/<username>/gmail-stats:v1.1.0 python main.py --help

# 7. Update production
# Edit docker-compose.yml to use new version
docker-compose pull
docker-compose up -d
```

## Resources

- [GitHub Container Registry Docs](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Docker Build Push Action](https://github.com/docker/build-push-action)
- [Docker Metadata Action](https://github.com/docker/metadata-action)

## Support

For issues with:
- **Workflows**: Check Actions tab logs
- **GHCR**: Check GitHub Packages documentation
- **Docker Build**: Test locally first
- **Application**: See main README.md
