param(
    [string]$OutputPath = (Join-Path (Split-Path $PSScriptRoot -Parent) '..\AI_Travel_Planner.zip')
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$projectRoot = [IO.Path]::GetFullPath((Split-Path $PSScriptRoot -Parent))
$archivePath = [IO.Path]::GetFullPath($OutputPath)
if ([IO.Path]::GetExtension($archivePath) -ne '.zip') { throw 'Output must be a ZIP archive.' }
if (Test-Path -LiteralPath $archivePath) { throw "Archive already exists. Choose a new OutputPath: $archivePath" }
$excludedDirectories = @('.venv', 'instance', '__pycache__', '.pytest_cache', '.qa', '.git', 'node_modules')

function Get-ProjectFiles([string]$Directory) {
    foreach ($entry in Get-ChildItem -LiteralPath $Directory -Force) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
        if ($entry.PSIsContainer) {
            if ($excludedDirectories -notcontains $entry.Name -and -not ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                Get-ProjectFiles $entry.FullName
            }
        } elseif (($entry.Name -notlike '.env*' -or $entry.Name -eq '.env.example') -and
            $entry.Name -ne '.session-key' -and
            @('.pyc', '.zip', '.db', '.sqlite', '.sqlite3', '.log') -notcontains $entry.Extension) {
            $entry
        }
    }
}

$archiveStream = [IO.File]::Open($archivePath, [IO.FileMode]::CreateNew)
$archive = [IO.Compression.ZipArchive]::new($archiveStream, [IO.Compression.ZipArchiveMode]::Create)
$count = 0
try {
    foreach ($file in Get-ProjectFiles $projectRoot) {
        $relative = $file.FullName.Substring($projectRoot.Length + 1).Replace('\', '/')
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $file.FullName,
            'ai_travel_planner/' + $relative, [IO.Compression.CompressionLevel]::Optimal) | Out-Null
        $count++
    }
} finally {
    $archive.Dispose()
    $archiveStream.Dispose()
}
Write-Output "Packaged $count files: $archivePath"
