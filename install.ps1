# Research Wrapped installer for Windows. Paste this into PowerShell:
#
#   powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.ps1 | iex"
#
# Everything goes into one folder, "Research Wrapped" in your user folder. It needs no
# administrator password and changes nothing outside that folder. To remove it all, delete
# the folder. Running the same line again updates the program, keeps your settings and saved
# lookups, and makes the video again.
#
# For testing: RW_DIR (install folder), RW_SOURCE (a git checkout to copy the program from
# instead of downloading it), RW_YES=1 (don't ask anything), RW_ARGS (extra options for wrapped.py).

[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Install-ResearchWrapped {
	# Set inside the function, so they don't stay changed in your PowerShell window afterwards
	$ErrorActionPreference = 'Stop'
	$ProgressPreference = 'SilentlyContinue'  # the progress bar makes downloads much slower in Windows PowerShell
	$Repo = 'hareshsuppiah/research-wrapped-2026'
	$NodeLine = 'latest-v24.x'
	$Dir = if ($env:RW_DIR) { $env:RW_DIR } else { Join-Path $HOME 'Research Wrapped' }
	$Tools = Join-Path $Dir '.tools'
	$Ask = -not $env:RW_YES

	# Never write into someone's own folder that happens to have the same name
	if ((Test-Path $Dir) -and -not (Test-Path (Join-Path $Dir 'wrapped.py')) -and (Get-ChildItem -Force $Dir | Select-Object -First 1)) {
		throw "There's already a folder at $Dir that isn't Research Wrapped. Rename or move it, then paste the line again."
	}

	Write-Host ''
	Write-Host "Research Wrapped will be set up in: $Dir"
	Write-Host ''
	Write-Host 'Into that folder only, it downloads:'
	Write-Host "  - the Research Wrapped program, from github.com/$Repo"
	Write-Host '  - uv, which runs the Python part, from astral.sh. uv then downloads Python.'
	Write-Host '  - Node.js, which makes the video, from nodejs.org (checked against its published checksum)'
	Write-Host '  - the video tools: Remotion and the packages it needs, from npmjs.com, and a'
	Write-Host '    copy of Chrome with no window that Remotion uses to draw the frames'
	Write-Host ''
	Write-Host 'You need about 1.5 GB of free space. No administrator password is needed and nothing outside'
	Write-Host 'the folder is changed. To remove everything later, delete the folder.'
	Write-Host ''
	if ($Ask) { [void](Read-Host 'Press Enter to continue, or Ctrl+C to stop') }

	# Windows won't let anyone read a browser's history while the browser is open
	if ($Ask) {
		$names = @{ chrome = 'Chrome'; msedge = 'Edge'; brave = 'Brave'; vivaldi = 'Vivaldi'; firefox = 'Firefox' }
		$open = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $names.ContainsKey($_.ProcessName) } |
			ForEach-Object { $names[$_.ProcessName] } | Sort-Object -Unique)
		if ($open.Count) {
			Write-Host "These browsers are open: $($open -join ', ')."
			Write-Host 'Close the ones you read papers in, including any icon near the clock, so their history can be read.'
			[void](Read-Host 'Then press Enter')
		}
	}

	$tmp = Join-Path ([IO.Path]::GetTempPath()) ("research-wrapped-" + [guid]::NewGuid())
	New-Item -ItemType Directory -Force -Path $tmp, $Dir, $Tools | Out-Null
	# Settings changed below are put back at the end, even if this was pasted straight into PowerShell
	$envNames = 'Path', 'UV_UNMANAGED_INSTALL', 'UV_PYTHON_INSTALL_DIR', 'UV_PYTHON_PREFERENCE', 'UV_CACHE_DIR',
		'npm_config_cache', 'PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV', 'NODE_OPTIONS', 'NODE_PATH'
	$savedEnv = @{}
	foreach ($n in $envNames) { $savedEnv[$n] = [Environment]::GetEnvironmentVariable($n, 'Process') }
	try {
		# 1. The program. Your settings (config.toml), lookups (data\) and videos (out\) are kept.
		$zip = Join-Path $tmp 'program.zip'
		if ($env:RW_SOURCE) {
			Write-Host "Copying the program from $env:RW_SOURCE..."
			git -C $env:RW_SOURCE archive --format=zip --prefix=program/ -o $zip HEAD
			if ($LASTEXITCODE) { throw "Couldn't copy the program from $env:RW_SOURCE." }
		} else {
			Write-Host 'Downloading the program...'
			Invoke-WebRequest "https://codeload.github.com/$Repo/zip/refs/heads/main" -OutFile $zip -UseBasicParsing
		}
		Expand-Zip $zip (Join-Path $tmp 'program')
		$top = Get-ChildItem (Join-Path $tmp 'program') -Directory | Select-Object -First 1
		# robocopy merges into the existing folder (Copy-Item can nest folders inside themselves)
		robocopy $top.FullName $Dir /E /NFL /NDL /NJH /NJS /NP | Out-Null
		if ($LASTEXITCODE -ge 8) { throw "Couldn't copy the program into $Dir." }

		# 2. uv, kept in the folder. "Unmanaged" means it changes nothing else: no PATH changes
		# and no install record in AppData.
		$uv = Join-Path $Tools 'bin\uv.exe'
		if (-not (Test-Path $uv)) {
			Write-Host 'Installing uv...'
			$env:UV_UNMANAGED_INSTALL = Join-Path $Tools 'bin'
			$script = Join-Path $tmp 'uv-install.ps1'
			Invoke-WebRequest 'https://astral.sh/uv/install.ps1' -OutFile $script -UseBasicParsing
			# Its messages only matter if it fails (it warns when you have your own uv, which is fine)
			$log = Join-Path $tmp 'uv-install.log'
			$ErrorActionPreference = 'Continue'  # Windows PowerShell treats any message on stderr as an error here
			& powershell -NoProfile -ExecutionPolicy ByPass -File $script *> $log
			$ErrorActionPreference = 'Stop'
			if (-not (Test-Path $uv)) {
				Get-Content $log | Write-Host
				throw "uv didn't install (see above)."
			}
		}

		# 3. Node.js, the official build for this computer, checked against nodejs.org's checksums
		$node = Join-Path $Tools 'node'
		if (-not (Test-Path (Join-Path $node 'node.exe'))) {
			Write-Host 'Installing Node.js...'
			$arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'x64' }
			$base = "https://nodejs.org/dist/$NodeLine"
			$sums = (Invoke-WebRequest "$base/SHASUMS256.txt" -UseBasicParsing).Content
			if ($sums -is [byte[]]) { $sums = [Text.Encoding]::UTF8.GetString($sums) }
			$line = ($sums -split "`n") | Where-Object { $_ -match "^([0-9a-f]{64})\s+(node-v[\d.]+-win-$arch\.zip)\s*$" } | Select-Object -First 1
			if (-not $line) { throw "nodejs.org has no Node.js download for win-$arch." }
			[void]($line -match "^([0-9a-f]{64})\s+(\S+)")
			$want, $file = $Matches[1], $Matches[2]
			$download = Join-Path $tmp $file
			Invoke-WebRequest "$base/$file" -OutFile $download -UseBasicParsing
			$got = (Get-FileHash $download -Algorithm SHA256).Hash.ToLower()
			if ($got -ne $want) { throw "The Node.js download doesn't match its published checksum, so it wasn't used." }
			Expand-Zip $download (Join-Path $tmp 'node')
			$inner = Get-ChildItem (Join-Path $tmp 'node') -Directory | Select-Object -First 1
			if (Test-Path $node) { Remove-Item $node -Recurse -Force }
			Move-Item $inner.FullName $node
		}

		# 4. Make the video. Python, packages and caches all stay in the folder too.
		# Settings from your own Python or Node.js work are ignored here.
		foreach ($n in 'PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV', 'NODE_OPTIONS', 'NODE_PATH') {
			Remove-Item "Env:$n" -ErrorAction SilentlyContinue
		}
		$env:Path = "$node;$(Join-Path $Tools 'bin');$env:Path"
		$env:UV_PYTHON_INSTALL_DIR = Join-Path $Tools 'python'
		$env:UV_PYTHON_PREFERENCE = 'only-managed'
		$env:UV_CACHE_DIR = Join-Path $Tools 'uv-cache'
		$env:npm_config_cache = Join-Path $Tools 'npm-cache'
		Write-Host ''
		Push-Location $Dir
		try {
			$extra = if ($env:RW_ARGS) { $env:RW_ARGS -split '\s+' } else { @('--open') }
			& $uv run python wrapped.py @extra
			if ($LASTEXITCODE) { throw 'Research Wrapped stopped before the video was made (see above).' }
		} finally {
			Pop-Location
		}
		Write-Host ''
		Write-Host 'To make it again, or to update it, paste the same line into PowerShell.'
	} finally {
		foreach ($n in $envNames) { [Environment]::SetEnvironmentVariable($n, $savedEnv[$n], 'Process') }
		Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
	}
}

function Expand-Zip($zip, $dest) {
	# tar.exe (built into Windows 10 and 11) unpacks large zips far faster than Expand-Archive
	New-Item -ItemType Directory -Force -Path $dest | Out-Null
	$tar = Join-Path $env:SystemRoot 'System32\tar.exe'
	if (Test-Path $tar) {
		& $tar -xf $zip -C $dest
		if (-not $LASTEXITCODE) { return }
	}
	Expand-Archive $zip $dest -Force
}

Install-ResearchWrapped
