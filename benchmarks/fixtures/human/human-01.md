# Debugging Slow Docker Builds

Waiting six minutes for a one-line code change to rebuild inside a container gets old fast. Most of that time usually goes to cache misses on dependencies that did not even change.

## Layer Caching Traps

Docker builds images layer by layer. If one step changes, every command below it runs again from scratch. The biggest trap I see is copying the whole project before running package installs. When you copy everything early, touching a single test file invalidates your cache. The engine downloads hundreds of packages again. That burns several minutes.

Moving that broad copy step towards the bottom avoids the penalty entirely.

## Dependency Separation

The fix is simple. Copy only the dependency declarations first, such as package.json and the lockfile. Run your install command right after that. Then copy the remaining source files into the image. This keeps your heavy dependency layer untouched as long as you haven't added or updated a library.

## BuildKit

BuildKit maps out dependencies between build stages and runs independent jobs at the same time. You enable it by setting DOCKER_BUILDKIT=1 in your shell profile. In my tests, BuildKit shaved about 40 seconds off clean builds.

## Multi-Stage Builds

Compilers and testing libraries do not belong in production. A multi-stage build lets you compile binaries inside a heavy image, then copy only the final executable into a slim runtime. Our finished image dropped from 1 GB down to roughly 85 MB.
