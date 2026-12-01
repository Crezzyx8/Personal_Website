param([Parameter(Mandatory=$true)][string]$JobFolder)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$data = Get-Content -LiteralPath (Join-Path $JobFolder 'narration.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice = $synth.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $data.language
    } | Select-Object -First 1
    if (-not $voice) { exit 2 }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $synth.Rate = 0
    for ($i = 0; $i -lt $data.lines.Count; $i++) {
        $synth.SetOutputToWaveFile((Join-Path $JobFolder "voice-$i.wav"))
        $synth.Speak([string]$data.lines[$i])
        $synth.SetOutputToNull()
    }
} finally { $synth.Dispose() }
