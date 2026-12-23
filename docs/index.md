# HelpDesk360 handbook

Use HelpDesk360 to report a campus IT problem, follow it to resolution and see which team is responsible. This handbook covers the local pilot, including its API, security boundaries and the steps to restore a backup.

[Open the local service desk](https://localhost:8443/){ .md-button .md-button--primary }
[Explore the workspace](interface.md){ .md-button }

## Install on your computer

<div class="grid cards" markdown>

-   **Windows**

    Run Docker Desktop with Ubuntu on WSL 2. Follow separate PowerShell and Ubuntu steps.

    [Windows setup →](getting-started/windows.md)

-   **Arch Linux**

    Install the engine, Compose and Buildx with pacman. Check systemd and socket permissions.

    [Arch setup →](getting-started/arch.md)

-   **Ubuntu or Debian**

    Configure Docker's signed package source for the correct distribution and release.

    [Ubuntu and Debian setup →](getting-started/ubuntu.md)

</div>

## Choose a task

| I want to… | Start here |
|---|---|
| Log in, find the local password or load examples | [First launch](getting-started/launch.md) |
| Report a problem, work a queue, approve a change or present a demo | [Complete user guide](user-guide.md) |
| Understand how the server protects tickets and tracks time | [Architecture](architecture.md) and [walkthrough](technical-walkthrough.md) |
| Integrate or develop the application | [HTTP API](api/README.md), [development](development.md) and [tests](testing.md) |
| Investigate a failure or restore data | [Troubleshooting](troubleshooting.md) and [operations](deployment.md) |
| Review scope, evidence and release gates | [Requirements](requirements.md), [security](security.md) and [report](final-report.md) |

!!! warning "Fictional data only"
    The local realm uses one generated password for all test accounts. Keep the pilot on loopback. Do not paste credentials or personal information into tickets, screenshots or articles.

Search for a control, role or error message with the search box. The built handbook and its diagrams are served locally. The installation links to vendor sites require internet access.
