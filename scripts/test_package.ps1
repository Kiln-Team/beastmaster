# Tests package_mod.ps1 and package_packs.ps1 with made-up packs: what the zips hold, what their README.txt says, and what is
# refused. Every folder it makes in %TEMP% is removed at the end. Exit code 0 = all passed.
$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$script:fails = 0
$script:made = New-Object System.Collections.ArrayList
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Check([bool]$cond, [string]$what) {
    if ($cond) { "ok   $what" } else { "FAIL $what"; $script:fails++ }
}
function New-TempDir([string]$name) {
    $d = Join-Path ([System.IO.Path]::GetTempPath()) ("beastmaster test " + $name + " " + [guid]::NewGuid().ToString("N").Substring(0, 8))
    New-Item -ItemType Directory -Force $d | Out-Null
    [void]$script:made.Add($d)
    return $d
}
function Write-File([string]$path, [string]$text) {
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    [System.IO.File]::WriteAllText($path, $text)
}
try {
$xc = New-TempDir "packs [x]"
Write-File (Join-Path $xc "emf_fake_pack\mod.json") '{"id": "emf_fake_pack", "capabilities": ["patch"]}'
Write-File (Join-Path $xc "emf_fake_pack\src\mod.lua") "-- a fake pack"
Write-File (Join-Path $xc "emf_other_pack\mod.json") '{"id": "emf_other_pack", "capabilities": ["patch"]}'
# package_packs.ps1: the same prebuilt packs as an optional download for a mod on Kiln (mods\<pack>\, README.txt)
$ppOut = New-TempDir "packs out [x]"
# the Kiln both READMEs must ask for: package_mod.ps1's own
$kilnMin = [regex]::Match([System.IO.File]::ReadAllText((Join-Path $repo "scripts\package_mod.ps1")), '(?m)^\$kilnMin = "([^"]+)"').Groups[1].Value
if (-not $kilnMin) { throw "package_mod.ps1 names no `$kilnMin" }
$kilnAsked = "Kiln $([regex]::Escape($kilnMin)) or newer"
$msg = ""
try { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Fake Armour" -For Beastmaster -Packs (Join-Path $xc "emf_fake_pack") -Version 1.2.3 -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -eq "") "package_packs.ps1 packages a prebuilt pack ($msg)"
$ppZip = Join-Path $ppOut "Fake-Armour-1.2.3.zip"
if (Test-Path -LiteralPath $ppZip) {
    $za = [System.IO.Compression.ZipFile]::OpenRead($ppZip)
    $names = @($za.Entries | ForEach-Object { $_.FullName })
    $readme = ""
    $e = $za.GetEntry("Fake-Armour-1.2.3/README.txt")
    if ($e) { $r = New-Object System.IO.StreamReader($e.Open()); $readme = $r.ReadToEnd(); $r.Dispose() }
    $za.Dispose()
    Check (($names -contains "Fake-Armour-1.2.3/mods/emf_fake_pack/mod.json") -and ($names -contains "Fake-Armour-1.2.3/mods/emf_fake_pack/src/mod.lua")) "the packs zip has mods\<pack>\ with mod.json and src\mod.lua"
    Check (-not @($names | Where-Object { $_ -match "emf_other_pack" }).Count) "the packs zip has only the named packs"
    Check (($readme -match "^Fake Armour 1\.2\.3") -and ($readme -match "mods\\emf_fake_pack")) "its README.txt starts with the download's name and names the pack's folder"
    Check (($readme -match "needs Beastmaster") -and ($readme -match $kilnAsked) -and ($readme -match "Beastmaster works without it")) "its README.txt says which mod and which Kiln it needs, and that the mod works without it"
    Check (($readme -match "Add mods") -and ($readme -match "Remove:")) "its README.txt says how to add it in the Kiln Launcher and how to remove it"
    Check (-not ($readme -match "EMF\.exe|\bEML\b|ShroudForge|emf\\mods|Install a downloaded file")) "its README.txt sends nobody to another loader"
    Check ($names -contains "Fake-Armour-1.2.3/LICENSE.txt" -or -not ($readme -match "MIT")) "it names no licence it does not carry"
    Check (($readme -match "CC BY 4\.0") -and ($readme -match "made with Meshy") -and ($readme -match "creativecommons\.org/licenses/by/4\.0")) "its README.txt gives the art licence (CC BY 4.0) and the credit line"
    Check (-not @($names | Where-Object { $_.Contains("\") }).Count) "its entry names use '/'"
} else { Check $false "$ppZip was written" }
$msg = ""
$two = (Join-Path $xc "emf_fake_pack") + "," + (Join-Path $xc "emf_third_pack")  # one string, as powershell -File passes a list
Write-File (Join-Path $xc "emf_third_pack\mod.json") '{"id": "emf_third_pack", "capabilities": ["patch"]}'
Write-File (Join-Path $xc "emf_third_pack\src\mod.lua") "-- a third fake pack"
try { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Fake Armour" -For Beastmaster -Packs $two -Version 1.2.4 -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
$both = $false
if (Test-Path -LiteralPath (Join-Path $ppOut "Fake-Armour-1.2.4.zip")) {
    $za = [System.IO.Compression.ZipFile]::OpenRead((Join-Path $ppOut "Fake-Armour-1.2.4.zip"))
    $n2 = @($za.Entries | ForEach-Object { $_.FullName })
    $za.Dispose()
    $both = ($n2 -contains "Fake-Armour-1.2.4/mods/emf_fake_pack/mod.json") -and ($n2 -contains "Fake-Armour-1.2.4/mods/emf_third_pack/mod.json")
}
Check ($both -and $msg -eq "") "package_packs.ps1 takes a comma-separated list in one string ($msg)"
$msg = ""
try { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Fake Armour" -For Beastmaster -Packs (Join-Path $xc "emf_other_pack") -Version 1.2.3 -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check (($msg -match "emf_other_pack") -and ($msg -match "src\\mod\.lua")) "package_packs.ps1 refuses a pack without src\mod.lua and names it ($msg)"
$msg = ""
try { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Fake Armour" -For Beastmaster -Packs $xc -Version 1.2.3 -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -match "mod\.json") "package_packs.ps1 refuses a folder of packs ($msg)"
$msg = ""
try { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Fake Armour" -For Beastmaster -Packs (Join-Path $xc "emf_fake_pack") -Version "1.2" -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -match "x\.y\.z") "package_packs.ps1 wants a version of three numbers ($msg)"
# a file that is not the player's (a copy an editor kept, a build's log, a path of this PC) stops both scripts
foreach ($bad in @(@{f = "src\mod.lua.bak"; t = "x"; w = "mod\.lua\.bak"}, @{f = "src\note.lua"; t = ("-- from C:/" + "Users/" + "someone/x"); w = "note\.lua"},
                   @{f = "src\json.lua"; t = ("{""p"":""c:\\" + "users\\" + "someone""}"); w = "json\.lua"}, @{f = "src\drive.lua"; t = "-- E:/" + "some-folder/x"; w = "drive\.lua"})) {
    Write-File (Join-Path $xc "emf_bad_pack\mod.json") '{"id": "emf_bad_pack"}'
    Write-File (Join-Path $xc "emf_bad_pack\src\mod.lua") "-- fine, see https://example.org/x"
    Write-File (Join-Path $xc "emf_bad_pack\$($bad.f)") $bad.t
    foreach ($script in "package_packs", "package_mod") {
        $msg = ""
        try {
            if ($script -eq "package_mod") { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Packs (Join-Path $xc "emf_bad_pack") -Out $ppOut | Out-Null }
            else { & (Join-Path $repo "scripts\package_packs.ps1") -Name "Bad" -For Beastmaster -Packs (Join-Path $xc "emf_bad_pack") -Version 1.2.3 -Out $ppOut | Out-Null }
        } catch { $msg = $_.Exception.Message }
        Check (($msg -match $bad.w) -and ($msg -notmatch "someone")) "$script.ps1 refuses $($bad.f) and names it ($msg)"
    }
    Remove-Item -LiteralPath (Join-Path $xc "emf_bad_pack") -Recurse -Force
}
Check (-not (Test-Path -LiteralPath (Join-Path $ppOut "Bad-1.2.3.zip"))) "a refused pack leaves no zip"
# package_mod.ps1: one Lua mod as a download of its own (Beastmaster's own page), with the creature packs it
# uses: emf\mods\<id>\, mods\<pack>\ and README.txt in a top folder <Name>-<version>
$bmVer = (Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $repo "mods\beastmaster\mod.json") | ConvertFrom-Json).version
$bmTop = "Beastmaster-$bmVer"
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Packs (Join-Path $xc "emf_fake_pack") -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -eq "") "package_mod.ps1 packages Beastmaster with a pack ($msg)"
$bmZip = Join-Path $ppOut "$bmTop.zip"
if (Test-Path -LiteralPath $bmZip) {
    $za = [System.IO.Compression.ZipFile]::OpenRead($bmZip)
    $names = @($za.Entries | ForEach-Object { $_.FullName })
    $readme = ""
    $e = $za.GetEntry("$bmTop/README.txt")
    if ($e) { $r = New-Object System.IO.StreamReader($e.Open()); $readme = $r.ReadToEnd(); $r.Dispose() }
    $za.Dispose()
    Check (($names -contains "$bmTop/emf/mods/beastmaster/mod.json") -and ($names -contains "$bmTop/emf/mods/beastmaster/main.lua") -and ($names -contains "$bmTop/emf/mods/beastmaster/species.lua")) "the mod zip has the mod in emf/mods/beastmaster"
    Check (-not @("README.md", "MANUAL.md", "MODDING.md" | Where-Object { $names -notcontains "$bmTop/emf/mods/beastmaster/$_" }).Count) "the mod zip has its README, manual and page for modders"
    Check (($names -contains "$bmTop/mods/emf_fake_pack/mod.json") -and ($names -contains "$bmTop/mods/emf_fake_pack/src/mod.lua")) "the mod zip has the named pack in mods/"
    Check (-not @($names | Where-Object { $_ -match "emf_other_pack|/emf/mods/(?!beastmaster/)" }).Count) "the mod zip has only that mod and the named pack"
    Check (-not @($names | Where-Object { $_.Contains("\") }).Count) "its entry names use '/'"
    Check (($readme -match "Beastmaster $([regex]::Escape($bmVer))") -and ($readme -match "emf_fake_pack") -and ($readme -match "Install with Kiln") -and ($readme -match "Add mods")) "its README.txt names the mod, its version and the pack, and how to install them with Kiln"
    Check (($readme -match "needs $kilnAsked") -and ($readme -match "2 entries appear")) "its README.txt says which Kiln it needs and what the launcher shows"
    Check (-not ($readme -match "EMF\.exe|Install a downloaded file|needs EMF")) "its README.txt sends nobody to EMF"
    Check (($readme -match "MIT") -and ($readme -match "CC BY 4\.0") -and ($readme -match "made with Meshy") -and ($readme -match "our own")) "its README.txt gives the code's licence and, with packs, the art's"
    Check ($names -contains "$bmTop/LICENSE.txt") "the mod zip has the MIT licence's text"
} else { Check $false "$bmZip was written" }
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
$alone = $false
if (($msg -eq "") -and (Test-Path -LiteralPath $bmZip)) {
    $za = [System.IO.Compression.ZipFile]::OpenRead($bmZip)
    $names = @($za.Entries | ForEach-Object { $_.FullName })
    $readme = ""
    $e = $za.GetEntry("$bmTop/README.txt")
    if ($e) { $r = New-Object System.IO.StreamReader($e.Open()); $readme = $r.ReadToEnd(); $r.Dispose() }
    $za.Dispose()
    $alone = ($names -contains "$bmTop/emf/mods/beastmaster/mod.json") -and -not @($names | Where-Object { $_ -match "/mods/emf_" }).Count -and -not ($readme -match "CC BY")
}
Check $alone "package_mod.ps1 without -Packs ships the mod alone, with no art licence ($msg)"
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod no_such_mod -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -match "no_such_mod") "package_mod.ps1 refuses a mod that is not there and names it ($msg)"
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Packs (Join-Path $xc "emf_other_pack") -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check (($msg -match "emf_other_pack") -and ($msg -match "src\\mod\.lua")) "package_mod.ps1 refuses a pack without src\mod.lua and names it ($msg)"
# an empty pack (make_mod.py --empty-packs) ships, and the README says that it is empty
$ep = Join-Path $xc "emf_was_pack"
Write-File (Join-Path $ep "mod.json") '{"id":"emf_was_pack","name":"Was a pack","version":"4.0.0"}'
Write-File (Join-Path $ep "src\mod.lua") "-- Empty"
Write-File (Join-Path $ep "src\creatures.lua") "-- none`nreturn {}`n"
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Packs "$(Join-Path $xc "emf_fake_pack"),$ep" -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
$readme = ""
if (($msg -eq "") -and (Test-Path -LiteralPath $bmZip)) {
    $za = [System.IO.Compression.ZipFile]::OpenRead($bmZip)
    $e = $za.GetEntry("$bmTop/README.txt")
    if ($e) { $r = New-Object System.IO.StreamReader($e.Open()); $readme = $r.ReadToEnd(); $r.Dispose() }
    $za.Dispose()
}
Check (($readme -match "Was a pack 4\.0\.0 \(mods\\emf_was_pack\): empty") -and ($readme -match "3 entries appear: .* and its creature pack, 1 empty pack in the place of older ones")) "an empty pack is called empty in the README.txt ($msg)"
# -Kiln: a DLL that names a folder under C:\Users (its build's .pdb path) would tell every player a user name
$km = Join-Path $xc "kiln mod"
Write-File (Join-Path $km "kiln.mod.json") '{"id":"fake-rides","name":"Fake Rides","version":"0.1.0"}'
Write-File (Join-Path $km "FakeRides.dll") ("MZ C:\" + "Users\" + "someone\obj\FakeRides.pdb")  # in pieces: the public export refuses such a path
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Kiln $km -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check (($msg -match "FakeRides\.dll") -and ($msg -match "user") -and ($msg -notmatch "someone")) "package_mod.ps1 refuses a DLL with a user's folder in it and names the DLL, not the user ($msg)"
Write-File (Join-Path $km "FakeRides.dll") "MZ /_/obj/FakeRides.pdb"
$msg = ""
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Kiln $km -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
Check ($msg -eq "") "package_mod.ps1 takes a C# mod without one ($msg)"
# a mod of data only has its files in folders (Beastmaster Controller's blocks\keys.json)
Write-File (Join-Path $km "blocks\keys.json") "{}"
Write-File (Join-Path $km "blocks\old.pdb") "x"
try { & (Join-Path $repo "scripts\package_mod.ps1") -Mod beastmaster -Kiln $km -Out $ppOut | Out-Null } catch { $msg = $_.Exception.Message }
$za = [System.IO.Compression.ZipFile]::OpenRead($bmZip)
$kn = @($za.Entries | ForEach-Object { $_.FullName } | Where-Object { $_ -match "/kiln/mods/fake-rides/" })
$za.Dispose()
Check (($msg -eq "") -and ($kn -contains "$bmTop/kiln/mods/fake-rides/blocks/keys.json") -and ($kn.Count -eq 3)) "package_mod.ps1 takes a Kiln mod's folders too, without a .pdb ($msg $kn)"
Remove-Item -LiteralPath $ppOut -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $xc -Recurse -Force -ErrorAction SilentlyContinue
} finally {
    foreach ($d in $script:made) { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction SilentlyContinue }
}
if ($script:fails) { "$($script:fails) FAILED"; exit 1 }
"all passed"
