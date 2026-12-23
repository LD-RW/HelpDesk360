# Run on Windows

Use a current Windows 11 PC with hardware virtualization enabled, WSL 2 and Docker Desktop for Linux containers. The Windows browser displays the app. Ubuntu inside Windows runs the repository's shell scripts. You need administrator access for the initial system installation, internet access and enough disk space for images and persistent volumes. Check [Docker Desktop Windows requirements](https://docs.docker.com/desktop/setup/install/windows-install/) for Windows editions, resources and terms.

## 1. Install Ubuntu in WSL

Open **PowerShell as Administrator**. If Ubuntu is already installed, start with the second block.

```powershell
wsl --install -d Ubuntu
```

Restart Windows when prompted. Open **Ubuntu** from Start and create your Linux username and password. Password entry is invisible. This password is for Linux administration only. Back in PowerShell run

```powershell
wsl --update
wsl --version
wsl --list --verbose
```

Check for WSL 2.1.5 or later and a **2** in Ubuntu's VERSION column. If that column shows 1, back up important distribution files, then run `wsl --set-version Ubuntu 2` in PowerShell. Use the exact distribution name from the list. See [Microsoft's WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install).

## 2. Connect Docker Desktop

1. Download the installer for your processor from [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/). Run it, select the WSL 2 engine and restart if requested.
2. Start Docker Desktop and wait for the engine to start. In **Settings → General**, enable the WSL 2 based engine where that option appears.
3. In **Settings → Resources → WSL Integration**, enable Ubuntu and apply the changes. If the integration page is absent, switch Docker Desktop to Linux containers. See [Docker's WSL integration guide](https://docs.docker.com/desktop/features/wsl/).
4. Open a new Ubuntu terminal. Avoid installing a second Docker Engine inside Ubuntu when using Desktop integration.

## 3. Prepare the project in Ubuntu

Run **all remaining shell commands in Ubuntu**, as your normal Linux user. Store the clone in the Linux home directory so executable flags, line endings and private file permissions work correctly.

```bash
sudo apt update
sudo apt install -y git python3 openssl curl ca-certificates
docker version
docker compose version
docker buildx version
python3 --version
```

Expect Docker client and server sections, Compose v2 or newer, Buildx and Python 3.10 or newer. If Docker is missing or cannot connect, check Docker Desktop and Ubuntu integration before continuing.

```bash
mkdir -p ~/projects
cd ~/projects
git -c core.autocrlf=false clone --branch codex/helpdesk360 https://github.com/LD-RW/HelpDesk360.git
cd HelpDesk360
ops/up
docker compose ps
curl --cacert .private/cert/local.crt https://localhost:8443/health
```

If using an existing updated checkout, go directly to its root and run the final three commands. If GitHub asks for access, use your own authorized account. The launcher installs dependencies and creates the database, local realm and documentation. Expect six running services and an ok health response.

## 4. Open the pilot in Windows

Run these commands in Ubuntu. The second prints a private demo password. Copy only the value after the equals sign.

```bash
openssl x509 -in .private/cert/local.crt -noout -fingerprint -sha256
grep '^DEMO_PASSWORD=' .env
```

In the **Windows browser**, open [HelpDesk360](https://localhost:8443/). Verify the local certificate fingerprint before proceeding with the test certificate. Select **University sign in**, enter `student` and the generated password. Open [the installed handbook](https://localhost:8443/docs/) without signing in. Follow [first launch](launch.md) for optional example records before your first ticket.

## 5. Stop, resume and troubleshoot

In Ubuntu, run `docker compose stop` at the project root before shutting down Docker Desktop. To resume, start Docker Desktop, open Ubuntu and run

```bash
cd ~/projects/HelpDesk360
ops/up
```

- **Virtualization errors** — Check virtualization in Task Manager → Performance → CPU and enable it in firmware if allowed. Reboot and repeat the WSL checks.
- **Ubuntu health works but Windows cannot connect** — Run `Test-NetConnection localhost -Port 8443` in PowerShell. Check port conflicts, VPN and local forwarding. Keep the published port on loopback.
- **Bad interpreter or permission denied** — Check `pwd` and `git ls-files --eol ops/up`. Use the Linux home directory and an LF checkout. Avoid running the launcher in PowerShell, a Windows-mounted folder or as root.
- **Integration disappeared** — Save work in every WSL distribution. In PowerShell, `wsl --shutdown` stops all distributions. Restart Docker Desktop and Ubuntu, then rerun `docker version`.
