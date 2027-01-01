# Automated setup helper for SKY130A Open-Source EDA Toolchain on Windows
# Sets up WSL2 Ubuntu + Docker info for hpretl/iic-osic-tools (contains Yosys, OpenROAD,
# Magic, Netgen, KLayout, Xschem, ngspice, Verilator, cocotb, and SKY130A PDK).

Write-Host "=== sky130_sd16_pro EDA Environment Setup ===" -ForegroundColor Cyan

$wslList = wsl -l -q 2>$null
if (-not $wslList) {
    Write-Host "[1/3] No WSL distro detected. Run the following in an elevated PowerShell:" -ForegroundColor Yellow
    Write-Host "      wsl --install -d Ubuntu-24.04" -ForegroundColor White
    Write-Host "      (Reboot Windows if prompted, then complete Ubuntu username/password setup.)" -ForegroundColor Gray
} else {
    Write-Host "[1/3] WSL distro(s) found:" -ForegroundColor Green
    $wslList | ForEach-Object { Write-Host "      - $_" }
}

$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
    Write-Host "[2/3] Docker not found. Install Docker Desktop with WSL2 backend:" -ForegroundColor Yellow
    Write-Host "      winget install Docker.DockerDesktop" -ForegroundColor White
} else {
    Write-Host "[2/3] Docker found: $($docker.Source)" -ForegroundColor Green
}

Write-Host "[3/3] Once Docker Desktop + WSL2 are running, pull & launch the full SKY130A suite:" -ForegroundColor Cyan
Write-Host "      docker pull hpretl/iic-osic-tools:latest" -ForegroundColor White
Write-Host "      docker run --rm -it -v 'C:\Users\AKSHAY\Downloads\chip:/foss/designs/chip' hpretl/iic-osic-tools:latest" -ForegroundColor White
Write-Host "      Inside container: cd /foss/designs/chip && make model && make rtl-sim" -ForegroundColor Gray
