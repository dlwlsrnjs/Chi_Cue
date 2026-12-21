using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows.Forms;

// Windows x64, .NET Framework 4.8. All app resources are built into this file.
internal static class ChiCue {
    static Stream Resource(string name) {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }
    static string Hash(Stream s) {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(s)).Replace("-", "").ToLowerInvariant();
    }
    internal static void Install(string dir, Action<string> status, Action<string,string> fetch) {
        Directory.CreateDirectory(dir);
        string[] entries;
        using (var reader = new StreamReader(Resource("runtime.lock")))
            entries = reader.ReadToEnd().Split(new char[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries);
        int n=0;
        foreach (string line in entries) {
            string[] fields=line.Split(new char[]{' '}, StringSplitOptions.RemoveEmptyEntries);
            string file=Path.Combine(dir,"component.zip");
            status(String.Format("구성 요소 준비 중  {0} / {1}    {2}",++n,entries.Length,fields[0].Split(new char[]{'-'}, StringSplitOptions.None)[0]));
            fetch(fields[2],file);
            using (var input = File.OpenRead(file))
                if (Hash(input)!=fields[1]) throw new InvalidDataException("다운로드 파일 검증 실패: "+fields[0]);
            ZipFile.ExtractToDirectory(file,dir);
            File.Delete(file);
        }
        using (var zip = new ZipArchive(Resource("app.zip"),ZipArchiveMode.Read))
            zip.ExtractToDirectory(dir);
    }
    [STAThread]
    static void Main() {
        Application.EnableVisualStyles();
        bool acquired;
        using(var guard = new Mutex(true, "Local\\ChiCue-Korean-Recorder",out acquired)) {
            if (!acquired) {
                MessageBox.Show("이미 열려 있는 녹화 창을 확인하세요.", "ChiCue");
                return;
            }
            try { Run(); }
            catch (Exception e) {
                MessageBox.Show("프로그램 준비에 실패했습니다. 네트워크, 남은 공간과 폴더 권한을 확인한 후 다시 실행하세요.\n\n"+e.Message,"ChiCue",MessageBoxButtons.OK,MessageBoxIcon.Error);
            }
        }
    }
    static void Run() {
        string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"ChiCue");
        string version;
        using (var a=Resource("app.zip")) using (var b=Resource("runtime.lock"))
            version="ko-"+Hash(a).Substring(0,14)+"-"+Hash(b).Substring(0,10);
        string dir=Path.Combine(root,version);
        if (!Directory.Exists(dir)) {
            if(MessageBox.Show("처음 한 번 Python과 녹화 구성 요소 약 80MB를 python.org 및 files.pythonhosted.org에서 받습니다.\n현재 사용자 폴더에 설치합니다. 녹화 영상은 이 PC에만 저장됩니다.\n\n계속하시겠습니까?", "ChiCue 한국어 녹화기",MessageBoxButtons.YesNo)!=DialogResult.Yes) return;
            Directory.CreateDirectory(root);
            string temp=Path.Combine(root,Guid.NewGuid().ToString("N"));
            using (var form = new Form()) using (var label=new Label()) using (var client=new WebClient()) {
                form.Text="ChiCue · 첫 실행 준비";
                form.Width=490; form.Height=114; form.ControlBox=false;
                form.StartPosition=FormStartPosition.CenterScreen;
                label.AutoSize=true;label.Left=25;label.Top=23;
                form.Controls.Add(label);form.Show();
                ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
                try {
                    Install(temp, s=>{label.Text=s;form.Refresh();Application.DoEvents();},
                        (url,file)=>{
                            var pending=client.DownloadFileTaskAsync(new Uri(url),file);
                            while(!pending.IsCompleted){Application.DoEvents();Thread.Sleep(60);}
                            pending.GetAwaiter().GetResult();
                        });
                    Directory.Move(temp,dir);
                } finally {
                    form.Close();
                    if(Directory.Exists(temp)) Directory.Delete(temp,true);
                }
            }
        }
        var psi=new ProcessStartInfo(Path.Combine(dir,"python.exe"),"-B human_app.py");
        psi.UseShellExecute=false;psi.CreateNoWindow=true;psi.WorkingDirectory=dir;
        psi.EnvironmentVariables["CHI_CUE_DATA_DIR"]=root;
        using (var child=Process.Start(psi)) {
            child.WaitForExit();
            if (child.ExitCode!=0) MessageBox.Show("녹화기가 종료되었습니다. Edge 또는 Chrome과 설치 상태를 확인하세요.","ChiCue");
        }
    }
}
