# 把任意外部词表（txt / json）转成 App 能导入的 CSV
#
# 用法（在 PowerShell 里跑）：
#   .\tools\convert-wordlist.ps1 -InputFile "D:\下载\cet4.txt" -OutputFile "D:\dancijiyi\素材\cet4.csv"
#
# 支持两种输入：
# 1) .txt 每行一个词： "abandon v. 放弃；抛弃" 或 "abandon /əˈbændən/ v. 放弃；抛弃"
#    —— 第 1 个空格之前当单词，其余当释义；若第 2 段是 /.../ 形式则识别为音标
# 2) .json 数组：[{"word":"abandon","phonetic":"/əˈbændən/","translations":["v. 放弃"]}]
#    （KyleBing/english-vocabulary 等公开词表就是这种结构）
#
# 输出列：word,phonetic,meaning  —— 对应 App 导入页要求的列名
param(
    [Parameter(Mandatory = $true)][string]$InputFile,
    [Parameter(Mandatory = $true)][string]$OutputFile
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path $InputFile)) { throw "找不到输入文件：$InputFile" }

# 统一写成 UTF-8 无 BOM：App 的解析器能处理 BOM，但无 BOM 最省事
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('word,phonetic,meaning')

# CSV 转义：字段里有逗号/引号/换行就整体加引号，内部引号写成两个
function ConvertTo-CsvField([string]$s) {
    if ($null -eq $s) { return '' }
    $s = $s -replace '\r?\n', ' '
    if ($s -match '[,"]') { return '"' + ($s -replace '"', '""') + '"' }
    return $s
}

$count = 0
if ($InputFile -match '\.json$') {
    # JSON 结构：数组，每项取 word / phonetic / translations（或 translation）
    $data = Get-Content $InputFile -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($item in $data) {
        $word = [string]$item.word
        if ([string]::IsNullOrWhiteSpace($word)) { continue }
        $phonetic = [string]$item.phonetic
        $meaning = ''
        if ($item.PSObject.Properties.Name -contains 'translations') {
            $meaning = ($item.translations -join '；')
        } elseif ($item.PSObject.Properties.Name -contains 'translation') {
            $meaning = [string]$item.translation
        }
        $line = '{0},{1},{2}' -f (ConvertTo-CsvField $word), (ConvertTo-CsvField $phonetic), (ConvertTo-CsvField $meaning)
        [void]$sb.AppendLine($line)
        $count++
    }
}
else {
    # 纯文本：每行 "word [phonetic] meaning"
    foreach ($raw in Get-Content $InputFile -Encoding UTF8) {
        $line = $raw.Trim()
        if ([string]::IsNullOrWhiteSpace($line)) { continue }
        # 跳过表头
        if ($line -match '^(word|单词)\s*[,，\t ]') { continue }

        $parts = $line -split '\s+', 2
        $word = $parts[0].Trim()
        if ($word -notmatch '^[A-Za-z][A-Za-z''\-\. ]*$') { continue }   # 过滤非英文行

        $rest = if ($parts.Length -gt 1) { $parts[1].Trim() } else { '' }
        $phonetic = ''
        if ($rest -match '^[/\[].*?[/\]]\s*') {
            $m = [regex]::Match($rest, '^(/[^/]+/|\[[^\]]+\])')
            if ($m.Success) {
                $phonetic = $m.Value
                $rest = $rest.Substring($m.Length).Trim()
            }
        }
        $fields = @((ConvertTo-CsvField $word), (ConvertTo-CsvField $phonetic), (ConvertTo-CsvField $rest))
        [void]$sb.AppendLine(($fields -join ','))
        $count++
    }
}

[System.IO.File]::WriteAllText($OutputFile, $sb.ToString(), $utf8NoBom)
Write-Host "转换完成：$count 条 → $OutputFile"
Write-Host '下一步：把该 CSV 放进手机 /sdcard/Download，再在 App 里「导入词库（CSV）」选择它。'
