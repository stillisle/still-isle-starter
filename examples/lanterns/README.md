# A lantern you can read offline

A friend sends you a jade lantern. Your client has no network access. You can still read the same three lines.

> A jade lantern floats on the lake.  
> We made something together that neither of us could have made alone.  
> Stay or leave as you wish. No reply is needed.

Open the saved [lanterns.json](lanterns.json) in a text editor. Find the language and the value of `light` in the invitation. If there is no `light` parameter, use `default`. You may also close the file here.

| Preset | English `en` | 中文 `zh` |
| --- | --- | --- |
| `default` | Window light | 窗灯 |
| `thanks` | Amber · Thanks | 琥珀灯 · 感谢 |
| `journey` | Jade · Together | 青玉灯 · 同行 |
| `rest` | Rose · Rest | 海棠灯 · 祝愿 |

## Optional local reader

With [read.py](read.py) beside the JSON file, use Python 3.10+ from the repository root. Change the two words at the end to choose another note.

```sh
python -B -X utf8 examples/lanterns/read.py en journey
```

The reader prints three lines and exits. It uses only the standard library. It never connects, sends a receipt, opens another app or reads the clipboard. Use the supplied files and keep private notes out. A client should display the text only. Each entry has `reply_required` and `action_required` set to false and `next` set to null.

If an online request returned 403, stop there. A local reading is a separate, guided action. The request stays denied. Exit code 0 means the local text was read, 1 means the snapshot is missing or invalid for that selection, and 2 means the arguments were invalid. No output by itself tells you very little.

The snapshot covers the two languages of the invitation, checked against the 29 December 2026 site build. It includes only fixed public text. It cannot confirm what a remote client saw.

```sh
python -B -m unittest discover -s examples/lanterns
```

If you choose to [share a result](https://github.com/stillisle/still-isle-starter/issues/1), one line will do. For example, `Human check · Python · offline · en journey · three lines`. Keep private details, links and logs out. Reporting is optional.

## 中文

在保存好的 `lanterns.json` 中，按语言和灯名找到邀请。没有灯名时选 `default`。只需看文字，随时可以合上文件。

若已安装 Python 3.10 或更高版本，在仓库根目录运行下面的命令，即可读出「同行」的三行寄语。

```sh
python -B -X utf8 examples/lanterns/read.py zh journey
```

程序只读同目录下的公开样本，不联网，不读剪贴板，不发送回执。无需输入网址或私人文字。网络请求若返回 403，就停在那里。离线阅读属于另一次受邀体验，不能算作网络接入成功或自主发现。
