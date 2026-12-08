<#
.SYNOPSIS
    Chuyen nhanh phien ban JDK (8 / 11 / 17 / 21) trong phien PowerShell hien tai cho Maven.
.EXAMPLE
    . .\scripts\use-jdk.ps1 8
    . .\scripts\use-jdk.ps1 11
    . .\scripts\use-jdk.ps1 17
#>
param(
    [Parameter(Mandatory = $false)]
    [ValidateSet("8", "11", "17", "21")]
    [string]$Version = "11"
)

$adoptiumRoot = "C:\Program Files\Eclipse Adoptium"

if (-not (Test-Path $adoptiumRoot)) {
    Write-Error "Khong tim thay thu muc $adoptiumRoot"
    return
}

$jdkDir = Get-ChildItem -Path $adoptiumRoot -Directory |
          Where-Object { $_.Name -like "jdk-$Version.*" } |
          Sort-Object Name -Descending |
          Select-Object -First 1

if (-not $jdkDir) {
    Write-Error "Khong tim thay Temurin JDK $Version trong $adoptiumRoot"
    return
}

# Loai bo cac duong dan Eclipse Adoptium cu trong PATH cua phien hien tai de tranh trung lap
$pathParts = $env:Path -split ';' | Where-Object {
    $_ -and ($_ -notlike "$adoptiumRoot*")
}

$env:JAVA_HOME = $jdkDir.FullName
$env:Path = "$env:JAVA_HOME\bin;" + ($pathParts -join ';')

Write-Host "[OK] Da chuyen phien hien tai sang JDK $Version : $env:JAVA_HOME" -ForegroundColor Green
mvn -version
