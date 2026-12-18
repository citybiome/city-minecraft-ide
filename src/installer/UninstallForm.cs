using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

/// <summary>卸载窗口</summary>
class UninstallForm : Form
{
    const int W = 520, H = 300;
    private string dir;

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern bool ReleaseCapture();
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr SendMessage(IntPtr hWnd, int msg, IntPtr wParam, IntPtr lParam);

    public UninstallForm()
    {
        FormBorderStyle = FormBorderStyle.None;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(W, H);
        BackColor = T.Bg;
        DoubleBuffered = true;
        Text = "卸载 City Minecraft Java IDE";
        Region = new Region(T.Round(new Rectangle(0, 0, W, H), 14));

        dir = Path.GetDirectoryName(Application.ExecutablePath);

        MouseDown += delegate (object s, MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Left && e.Y < 56)
            {
                ReleaseCapture();
                SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero);
            }
        };
        Paint += delegate (object s, PaintEventArgs e)
        {
            using (Pen pen = new Pen(T.Line))
            using (System.Drawing.Drawing2D.GraphicsPath p = T.Round(new Rectangle(0, 0, W - 1, H - 1), 14))
                e.Graphics.DrawPath(pen, p);
        };

        Label title = new Label();
        title.Text = "卸载 City Minecraft Java IDE";
        title.Font = new Font("Microsoft YaHei UI", 12f, FontStyle.Bold);
        title.ForeColor = T.Text;
        title.SetBounds(28, 28, 420, 28);
        Controls.Add(title);

        Label msg = new Label();
        msg.Text = "会删除程序文件和快捷方式。\n你的 .minecraft 存档、模组、日志不会被删除。";
        msg.Font = new Font("Microsoft YaHei UI", 9.5f);
        msg.ForeColor = T.Muted;
        msg.SetBounds(28, 76, W - 56, 70);
        Controls.Add(msg);

        Label path = new Label();
        path.Text = dir;
        path.Font = new Font("Consolas", 8.5f);
        path.ForeColor = Color.FromArgb(100, 112, 128);
        path.SetBounds(28, 150, W - 56, 20);
        Controls.Add(path);

        Button yes = T.Flat("卸载", true);
        yes.SetBounds(W - 230, H - 64, 110, 40);
        yes.Click += delegate { DoUninstall(); };
        Controls.Add(yes);

        Button no = T.Flat("取消", false);
        no.SetBounds(W - 110, H - 64, 82, 40);
        no.Click += delegate { Close(); };
        Controls.Add(no);
    }

    private void DoUninstall()
    {
        Registry.Unregister();
        Shortcuts.RemoveAll();
        // 安全护栏：绝不能对磁盘根目录/系统目录执行 rmdir /s /q（会清掉整个盘）
        if (Installer.IsDriveRoot(dir) || Installer.IsSensitiveDir(dir))
        {
            try
            {
                MessageBox.Show(
                    "安装目录位于磁盘根目录或系统目录：\n" + dir +
                    "\n\n为避免误删整个磁盘，卸载程序不会删除这个目录。\n" +
                    "快捷方式和卸载登记已经移除。\n" +
                    "请手动删除该目录下属于本程序的文件和文件夹（CityIDE.exe、Uninstall.exe、server.py、web、packs、runtime、.webview2、workspace 等）。",
                    "卸载 City Minecraft Java IDE", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
            catch { }
            Close();
            return;
        }
        // 启动器可能还开着（CityIDE.exe + Python 后端），占着文件，先结束掉再删目录
        try
        {
            string full = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
            foreach (Process p in Process.GetProcesses())
            {
                try
                {
                    if (p.Id == Process.GetCurrentProcess().Id) continue;
                    string f = p.MainModule.FileName;
                    if (!string.IsNullOrEmpty(f) && f.StartsWith(full, StringComparison.OrdinalIgnoreCase))
                        p.Kill();
                }
                catch { }
            }
        }
        catch { }
        try { System.Threading.Thread.Sleep(400); } catch { }

        // 写一个 bat：等本进程退出后删安装目录；bat 放 %TEMP%，写不进去就放安装目录的上一级
        string script =
            "@echo off\r\n" +
            "cd /d \"%SystemRoot%\"\r\n" +
            "ping -n 3 127.0.0.1 >nul\r\n" +
            "taskkill /f /im CityIDE.exe >nul 2>&1\r\n" +
            "rmdir /s /q \"" + dir + "\"\r\n" +
            "del /q \"%~f0\" >nul 2>&1\r\n";
        string bat = null;
        try
        {
            bat = Path.Combine(Path.GetTempPath(), "cityide-uninstall.bat");
            File.WriteAllText(bat, script, System.Text.Encoding.Default);
        }
        catch { bat = null; }
        if (bat == null)
        {
            try
            {
                bat = Path.Combine(Path.GetDirectoryName(dir), "cityide-uninstall.bat");
                File.WriteAllText(bat, script, System.Text.Encoding.Default);
            }
            catch { bat = null; }
        }
        if (bat != null)
        {
            try
            {
                Process.Start(new ProcessStartInfo("cmd.exe", "/c \"" + bat + "\"")
                {
                    CreateNoWindow = true,
                    UseShellExecute = false,
                    WorkingDirectory = Path.GetDirectoryName(bat)
                });
            }
            catch { }
        }
        Close();
    }
}
