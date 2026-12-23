# Run on Arch Linux and derivatives

These steps target current Arch Linux with systemd. On EndeavourOS or Manjaro, use the distribution's own repositories, update guidance and kernel. Package delivery can lag Arch. Avoid adding Arch repositories to another distribution. For a machine with a working Docker installation, skip package installation and verify your tools in step 3.

## 1. Install packages

Open a terminal with sudo access. Review pending system updates first. The following command upgrades the system and installs Git, Python, OpenSSL, curl, Docker Engine and both CLI plugins. Arch expects full system upgrades. Schedule a reboot if the kernel changes.

```bash
sudo pacman -Syu --needed git python openssl curl ca-certificates docker docker-compose docker-buildx
```

The package names are [docker](https://archlinux.org/packages/extra/x86_64/docker/), [docker-compose](https://archlinux.org/packages/extra/x86_64/docker-compose/) and [docker-buildx](https://archlinux.org/packages/extra/x86_64/docker-buildx/). This project uses the command `docker compose` with a space.

## 2. Start Docker and authorize a trusted operator

```bash
sudo systemctl enable --now docker.service
systemctl is-active docker.service
sudo docker run --rm hello-world
```

Expect active and the Docker welcome message. Enabling the service also starts it on future boots. If you only want it for this session use `sudo systemctl start docker.service` instead.

The launcher runs as your normal user. Skip the following command if your user already has authorized Docker access. Membership in the docker group gives [root-level control of this host](https://docs.docker.com/engine/install/linux-postinstall/). Use only on a trusted machine where you administer Docker. On a managed device request an approved Docker context.

```bash
sudo usermod -aG docker "$USER"
```

Log out of your desktop session and log back in to refresh group membership. Avoid running ops/up with sudo because it creates private local files in your checkout.

## 3. Confirm the engine and clone

```bash
id -nG
docker version
docker compose version
docker buildx version
python3 --version
openssl version
```

Docker should report a client and a server. Confirm Compose v2 or later and Python 3.10 or newer. The image build supplies the application versions of Python and Node. No global pip or npm installation is needed.

```bash
mkdir -p ~/projects
cd ~/projects
git clone --branch codex/helpdesk360 https://github.com/LD-RW/HelpDesk360.git
cd HelpDesk360
ops/up
docker compose ps
curl --cacert .private/cert/local.crt https://localhost:8443/health
```

For an existing checkout containing the implementation, start at ops/up from the repository root. Expect six services and an ok response. A private repository requires an authorized GitHub login.

## 4. Sign in and restart

```bash
openssl x509 -in .private/cert/local.crt -noout -fingerprint -sha256
grep '^DEMO_PASSWORD=' .env
```

Compare the fingerprint with the certificate at [the local service desk](https://localhost:8443/). Use **University sign in**, username `student` and the private generated value after the equals sign. Open [the handbook](https://localhost:8443/docs/). For optional example records, read [first launch](launch.md) before submitting your first ticket.

Stop the application with `docker compose stop`. For later sessions start Docker if necessary, then run

```bash
cd ~/projects/HelpDesk360
ops/up
```

## Arch-specific issues

- **Kernel module or network bridge errors after an update** — Check `uname -r`, `ls /usr/lib/modules` and `journalctl -u docker.service -b --no-pager -n 60`. If the running kernel no longer has installed modules, reboot into the updated kernel and retry the hello-world check.
- **Missing compose or buildx command** — Verify installed packages with `pacman -Q docker docker-compose docker-buildx`. Use the distribution packages together. Check for outdated user CLI plugins shadowing them.
- **Docker socket denied** — Confirm the active context with `docker context show`, group membership and service state. Log in again after a membership change. Never make the socket world-writable.
- **System Python rejects pip installs** — Run the container build or use an isolated environment for [documentation editing](../handbook.md). The browser test runner may need a supported Ubuntu environment for compatible shared libraries.
