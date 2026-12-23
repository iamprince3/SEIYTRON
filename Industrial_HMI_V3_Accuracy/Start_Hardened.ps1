$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if($root -ne 'D:\Project\Seiytron\Industrial_HMI_V3_Accuracy'){throw 'Unexpected SEIYTRON release directory.'}
$exe='D:\Project\CODESYS 3.5.22.50\CODESYS\Common\CODESYS.exe'
$ipc=Join-Path $root 'ipc'
$release=Get-Content -LiteralPath (Join-Path $root 'HARDENED_RELEASE.json') -Raw|ConvertFrom-Json
$project=Join-Path $root 'SEIYTRON_Industrial_HMI_V3_Production_Final.project'
if(!$release.software_gate_pass -or (Get-FileHash -LiteralPath $project -Algorithm SHA256).Hash -ne $release.native_sha256){throw 'Native reliability release integrity or acceptance gate failed.'}
function Get-State {try{Invoke-RestMethod 'http://127.0.0.1:8771/api/state' -TimeoutSec 2}catch{$null}}
function Get-Owner($port){
 $listeners=@(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
 if(!$listeners.Count){return $null}
 $ids=@($listeners.OwningProcess|Select-Object -Unique)
 if($ids.Count -ne 1){throw "Ambiguous port $port owner."}
 Get-CimInstance Win32_Process -Filter "ProcessId=$($ids[0])"
}
$s=Get-State
$owner=Get-Owner 8771
if($s -and $s.connected){
 if(!$owner -or $owner.CommandLine -notlike "*$root\server_hardened.py*"){throw 'Another native session is LIVE. Finish it before changing the release.'}
 Start-Process 'http://127.0.0.1:8771/'
 'Existing reliability native session is LIVE; no restart performed.'
 return
}
# Never overwrite a session that is still running or an unrelated IDE process.
$native=@(Get-CimInstance Win32_Process -Filter "Name='CODESYS.exe'")
foreach($n in $native){
 if($n.CommandLine -like "*$root\PLC_Bridge_Hardened.py*" -or $n.CommandLine -like "*$root\PLC_Bridge_Visible_V3.py*"){
  $logName=if($n.CommandLine -like '*PLC_Bridge_Hardened.py*'){'Hardened_Native_Bridge.log'}else{'V3_Visible_Bridge.log'}
  $bridgeLog=Get-Content -LiteralPath (Join-Path $root $logName) -Tail 15 -ErrorAction SilentlyContinue|Out-String
  if($bridgeLog -notmatch 'Application not logged in|Simulator session ended normally'){throw 'Existing native bridge may still be active. Do not force-close it.'}
  throw 'Old CODESYS window remains open. Close the idle/logged-out IDE normally, then run this launcher again.'
 }
 throw 'Another CODESYS instance is open. Close it normally to avoid two local simulator sessions.'
}
if(Test-Path -LiteralPath (Join-Path $ipc 'command.json')){throw 'Old pending command exists; inspect it before restart.'}
if(Test-Path -LiteralPath (Join-Path $ipc 'processing.json')){throw 'Old processing command exists; inspect it before restart.'}
$observer=Get-Owner 8770
if($observer){
 if($observer.CommandLine -notlike "*$root\managed_observer.py*" -and $observer.CommandLine -notlike "*$root\managed_observer_reliability.py*"){throw 'Port 8770 owned by a different process.'}
 Set-Content -LiteralPath (Join-Path $ipc 'observer-stop.flag') -Value stop -Encoding ascii
 $until=(Get-Date).AddSeconds(15)
 do{Start-Sleep -Milliseconds 300;$observer=Get-Owner 8770}while($observer -and (Get-Date)-lt $until)
 if($observer){throw 'Observer did not exit cooperatively; do not force-close.'}
}
if($owner){
 if($owner.CommandLine -notlike "*$root\server_v3.py*" -and $owner.CommandLine -notlike "*$root\server_hardened.py*"){throw 'Port 8771 owned by an unrelated process.'}
 $recheck=Get-State
 if($recheck -and $recheck.connected){throw 'Native connection recovered; no restart.'}
 # Only the identified stale local HTTP backend, not any CODESYS process.
 Stop-Process -Id $owner.ProcessId -ErrorAction Stop
}
$stamp=(Get-Date).ToString('yyyyMMddHHmmssfff')
foreach($name in @('snapshot.json','operations_snapshot.json','stop.flag','pause_reader.flag','paused_ack.json','observer-stop.flag','session.txt','bridge-exit.json','test_lock.json')){
 $file=Join-Path $ipc $name
 if(Test-Path -LiteralPath $file){Move-Item -LiteralPath $file -Destination (Join-Path $ipc ($name+'.prior.'+$stamp))}
}
$run=[guid]::NewGuid().ToString('N')
$run|Set-Content -LiteralPath (Join-Path $ipc 'session.txt') -Encoding ascii
Start-Process -FilePath $exe -ArgumentList '--profile="CODESYS V3.5 SP22 Patch 5"','--noUI','--runscript="D:\Project\Seiytron\Industrial_HMI_V3_Accuracy\PLC_Bridge_Hardened.py"' -WindowStyle Hidden
Start-Process -FilePath (Get-Command python).Source -ArgumentList (Join-Path $root 'server_hardened.py') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root 'Hardened_Server.log') -RedirectStandardError (Join-Path $root 'Hardened_Server_Errors.log')
$end=(Get-Date).AddMinutes(5);$first=$null;$ready=$false
while((Get-Date)-lt $end){
 $x=Get-State
 if($x -and $x.connected -and $x.session -eq $run){
  if($null -eq $first){$first=$x.coherent.heartbeat}
  elseif($x.coherent.heartbeat -gt $first){$ready=$true;break}
 }
 Start-Sleep -Milliseconds 500
}
if(!$ready){throw 'No advancing verified native heartbeat. No automatic retry or simulated fallback.'}
Start-Process -FilePath (Get-Command python).Source -ArgumentList (Join-Path $root 'managed_observer_reliability.py') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root 'Managed_Observer.log') -RedirectStandardError (Join-Path $root 'Managed_Observer_Errors.log')
$end=(Get-Date).AddSeconds(25);$ready=$false
while((Get-Date)-lt $end){
 $x=Get-State
 if($x -and $x.connected -and $x.session -eq $run -and $x.historian_ready){$ready=$true;break}
 Start-Sleep -Milliseconds 500
}
if(!$ready){throw 'Historian did not observe fresh native IDLE; production START remains inhibited.'}
Start-Process 'http://127.0.0.1:8771/'
'Native hardened V3 simulation and historian both verified; no batch automatically started.'
'Prior held plans remain in the database; use Archive held plan only after reviewing the evidence.'
'Historical Evidence Center: http://127.0.0.1:8771/evidence'
'Batch records: http://127.0.0.1:8770/'

