# Fixing Slow Docker Builds in Local Development

Waiting six minutes for a one-line code change to rebuild inside a container gets painful fast. Once you see where the cache breaks, you can usually drop that down under thirty seconds.

## Layer Caching Breaks Without You Noticing

Docker builds images layer by layer. If one step changes, every command below it runs again from scratch. The biggest trap I see is copying the whole project before running package installs. When you copy everything early, touching a single test file invalidates your cache. The engine downloads hundreds of packages again. That burns several minutes. I think this single mistake causes half of all slow build complaints. Moving that broad copy step towards the bottom avoids the penalty entirely.

## Splitting Your Dependency Step From Application Code

The fix here is simple. It takes two minutes to set up. First copy only the dependency declarations, such as package.json and the lockfile. Run your install command right after that. Then copy the remaining source files into the image. This keeps your heavy dependency layer untouched as long as you haven't added or updated a library.

## Turning On BuildKit for Parallel Execution

Old engines run steps in a strict single line. BuildKit is much smarter. It maps out dependencies between build stages and runs independent jobs at the same time. You enable it by setting the DOCKER_BUILDKIT environment variable to 1 in your shell profile. That is it. In my tests with our team repo, BuildKit shaved about 40 seconds off our clean runs.

## Trimming Context Bloat With a Proper Dockerignore

If you lack a dockerignore file, Docker sends your whole folder to the daemon before step one even starts. It wastes bandwidth. I once watched an engineer wait while Docker sent 2 GB over local sockets because node_modules and old git history sat in the directory. Create a dot-dockerignore file right now.

## Multi-Stage Builds to Keep Final Images Small

Compilers and testing libraries take up tons of space. They don't belong in production. Our finished image dropped from 1 GB down to roughly 85 MB.
