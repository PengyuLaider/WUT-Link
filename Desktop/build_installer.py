"""Build WUT Link with the inbox .NET Framework compiler and Windows Installer."""
import ctypes
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path

import msilib as m
from msilib import schema, sequence
from PIL import Image, ImageDraw
from msi_tables import Database, Page

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
APP_SOURCE = (HERE / "Program.cs").read_text("utf-8")
VERSION = re.search(r'AssemblyVersion\("(\d+\.\d+\.\d+)\.0"\)', APP_SOURCE).group(1)
PRODUCT = "WUT Link · 武理校园网助手"
CODE = re.search(r'ProductCode="([{}A-F0-9-]+)"', APP_SOURCE).group(1)
UPGRADE = "{AF842379-688D-4F2C-9156-72CC732AB478}"
FILES = {"MainExe": "WutLink.exe", "WlanDll": "Wut.Wlan.dll", "Watch": "Watch-Wifi.ps1",
         "Rules": "Network-Settings.ps1", "Portal": "Whut-Portal.ps1", "DefaultProfile": "WHUT-default.json"}


def make_icon(path):
    size = 256
    mask = Image.new("L", (size, size))
    ImageDraw.Draw(mask).rounded_rectangle((3, 3, 252, 252), radius=56, fill=255)
    img = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            t = (x + 1.3 * y) / (size * 2.3)
            img.putpixel((x, y), (int(27 + 67*t*t), int(151 - 82*t), int(255 - 22*t), 255))
    img.putalpha(mask)
    pen = ImageDraw.Draw(img)
    pen.polygon([(40, 179), (60, 163), (82, 139), (105, 103), (128, 57), (124, 100), (117, 143), (103, 166)], fill="#f4fcff")
    pen.polygon([(111, 166), (135, 131), (152, 95), (167, 43), (174, 91), (172, 128), (167, 157)], fill="#b0dfed")
    pen.polygon([(173, 157), (187, 124), (196, 89), (205, 118), (211, 147)], fill="#ffc27b")
    pen.polygon([(40, 187), (123, 174), (212, 155), (198, 173), (99, 196), (60, 199)], fill="#ffffff")
    pen.line([(49, 211), (75, 214), (101, 212), (133, 202), (165, 197), (191, 198)], fill="#ffce8d", width=6)
    img.save(str(path), sizes=[(n,n) for n in (16,24,32,48,64,128,256)])


def compile_app(stage):
    framework = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework/v4.0.30319"
    csc = str(framework / "csc.exe")
    common = [csc, "/nologo", "/optimize+", "/codepage:65001", "/platform:anycpu"]
    ico = stage / "WutLink.ico"
    make_icon(ico)
    wlan = stage / FILES["WlanDll"]
    subprocess.run(common + ["/target:library", "/reference:System.Security.dll",
        "/reference:System.Web.Extensions.dll", "/out:"+str(wlan), str(ROOT/"WlanClient.cs"),
        str(HERE/"UserSecret.cs"), str(HERE/"UuRemote.cs")], check=True)
    refs = [wlan, framework/"System.Xaml.dll", framework/"System.Web.Extensions.dll",
            framework/"Microsoft.CSharp.dll"] + [framework/"WPF"/(name+".dll") for name in ("PresentationCore","PresentationFramework","WindowsBase")]
    subprocess.run(common + ["/target:winexe", "/out:"+str(stage/FILES["MainExe"]), "/win32icon:"+str(ico),
        "/win32manifest:"+str(ROOT/"CampusWifi.manifest"), "/resource:"+str(HERE/"MainWindow.xaml")+",MainWindow.xaml",
        "/resource:"+str(ico)+",WutLink.ico"] + ["/reference:"+str(x) for x in refs] +
        [str(ROOT/"WifiProfile.cs")] + [str(HERE/n) for n in ("Program.cs","Shell.cs","Dashboard.cs","RemotePage.cs","Connection.cs","Appearance.cs","GlassSurface.cs")], check=True)


def compile_setup(stage,msi):
    framework=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework/v4.0.30319"
    digest=hashlib.sha256(msi.read_bytes()).hexdigest().upper()
    constants=stage/"Release.cs"
    constants.write_text('namespace WutLink { internal static class Release { public const string PackageName="%s", Sha256="%s"; } }'%(msi.name,digest),encoding="ascii")
    refs=[framework/"System.Xaml.dll",framework/"System.Web.Extensions.dll"]+[framework/"WPF"/(n+".dll") for n in ("PresentationCore","PresentationFramework","WindowsBase")]
    subprocess.run([str(framework/"csc.exe"),"/nologo","/optimize+","/codepage:65001","/platform:anycpu","/target:winexe",
        "/out:"+str(stage/"WUT-Link-Setup.exe"),"/win32icon:"+str(stage/"WutLink.ico"),"/win32manifest:"+str(ROOT/"CampusWifi.manifest"),
        "/resource:"+str(HERE/"Setup.xaml")+",Setup.xaml","/resource:"+str(stage/"WutLink.ico")+",WutLink.ico"]+
        ["/reference:"+str(x) for x in refs]+[str(x) for x in (constants,HERE/"Setup.cs",HERE/"Appearance.cs")],check=True)


def set_codepage(msi, stage):
    (stage/"language.idt").write_bytes(b"\r\n\r\n936\t_ForceCodepage\r\n")
    dll=ctypes.WinDLL("msi")
    handle=ctypes.c_uint()
    def check(code):
        if code: raise OSError(code, "Windows Installer code page")
    check(dll.MsiOpenDatabaseW(str(msi), ctypes.c_void_p(1), ctypes.byref(handle)))
    try:
        check(dll.MsiDatabaseImportW(handle, str(stage), "language.idt"))
        check(dll.MsiDatabaseCommit(handle))
    finally: dll.MsiCloseHandle(handle)


def wizard(db):
    add=db.add
    add("TextStyle",[("Normal","Microsoft YaHei UI",9,0,0),("Title","Microsoft YaHei UI",17,0x704820,1)])
    def page(name, first, default, cancel, title, body):
        d=Page(db,name,50,50,352,196,3,"WUT Link 安装程序",first,default,cancel)
        d.text("Heading",15,12,320,29,3,"{\\Title}"+title)
        d.text("Body",16,47,315,39,3,body)
        d.line("Divider",0,152,352,1)
        return d
    d=page("Welcome","Go","Go","Cancel","安装武理校园网助手","直接双击 MSI 默认仅为当前用户安装。要选择整台电脑安装，请从分享包运行 WUT-Link-Setup.exe。")
    go=d.pushbutton("Go",189,163,72,21,3,"安装","Cancel")
    go.event("EndDialog","Return")
    d.pushbutton("Cancel",269,163,67,21,3,"取消","Go").event("EndDialog","Exit")
    d=page("Maintenance","Repair","Repair","Cancel","维护 WUT Link","修复将还原已安装的程序文件。卸载会移除程序、开始菜单和启动项。本机账号配置可在应用设置中清除。")
    repair=d.pushbutton("Repair",105,163,72,21,3,"修复","Remove")
    repair.event("[REINSTALL]","ALL","1",1); repair.event("[REINSTALLMODE]","omus","1",2); repair.event("EndDialog","Return","1",3)
    remove=d.pushbutton("Remove",185,163,72,21,3,"卸载","Cancel")
    remove.event("[REMOVE]","ALL","1",1); remove.event("EndDialog","Return","1",2)
    d.pushbutton("Cancel",265,163,70,21,3,"取消","Repair").event("EndDialog","Exit")
    for name,title,body in [
        ("ExitDialog","设置已完成","安装后可在开始菜单打开 WUT Link。每个人在自己的 Windows 账户中填写校园网账号。"),
        ("FatalError","设置未完成","Windows Installer 未能完成操作。请查看系统提供的错误信息。"),
        ("UserExit","已取消设置","Windows Installer 已结束本次操作。")]:
        d=page(name,"Close","Close","Close",title,body)
        d.pushbutton("Close",265,163,70,21,3,"完成","Close").event("EndDialog","Return")
    progress=Page(db,"Progress",50,50,352,121,1,"WUT Link 安装程序","Activity",None,None)
    progress.text("Activity",16,19,319,35,3,"正在应用更改…")
    progress.control("Meter","ProgressBar",16,65,319,13,1,None,None,None,None)
    add("EventMapping",[("Progress","Meter","SetProgress","Progress"),("Progress","Activity","ActionText","Text")])


def package(stage):
    path=stage/("WUT-Link-"+VERSION+".msi")
    db=m.init_database(str(path),schema,"WUT Link",CODE,VERSION,"WUT Link Community")
    db.Close(); set_codepage(path, stage)
    db=m.OpenDatabase(str(path),m.MSIDBOPEN_TRANSACT)
    info=db.GetSummaryInformation(20)
    for key,value in [(m.PID_TEMPLATE,"Intel;2052"),(m.PID_PAGECOUNT,500),(m.PID_WORDCOUNT,10),
                      (m.PID_SUBJECT,"WUT Link"),(m.PID_CODEPAGE,936),(m.PID_APPNAME,"WUT Link Installer")]: info.SetProperty(key,value)
    info.Persist(); del info; db.Commit(); db.Close()
    db=Database(path)
    try: return fill_package(db,stage,path)
    finally: db.close()


def fill_package(db,stage,path):
    add=db.add
    for field,value in (("ProductName",PRODUCT),("ProductLanguage","2052")):
        db.execute("UPDATE \x60Property\x60 SET \x60Value\x60 = ? WHERE \x60Property\x60 = ?",(value,field))
    add("Property",[("ALLUSERS","2"),("MSIINSTALLPERUSER","1"),("UpgradeCode",UPGRADE),
        ("DefaultUIFont","Normal"),("INSTALLLEVEL","1"),("ARPPRODUCTICON","WutIcon.ico"),
        ("SecureCustomProperties","NEWERPRODUCT;OLDPRODUCTS;MSIINSTALLPERUSER"),
        ("ARPCOMMENTS","武汉理工大学校园网认证、联网监控与备用 Wi-Fi 自动切换。")])
    add("Directory",[("TARGETDIR",None,"SourceDir"),("ProgramFilesFolder","TARGETDIR","."),
        ("INSTALLDIR","ProgramFilesFolder","WUTLINK|WUT Link"),("ProgramMenuFolder","TARGETDIR","."),
        ("StartupFolder","TARGETDIR",".")])
    add("Feature",[("Application",None,"WUT Link",None,1,1,"INSTALLDIR",0)])
    cab=m.CAB("wutlink.cab")
    for key,name in FILES.items():
        file=stage/name if (stage/name).exists() else ROOT/name
        assert file.is_file()
        index,_=cab.append(str(file),name,key)
        comp="C_"+key
        component_id="{"+str(uuid.uuid5(uuid.UUID(UPGRADE[1:-1]),name)).upper()+"}"
        add("Component",[(comp,component_id,"INSTALLDIR",0,None,key)])
        add("FeatureComponents",[("Application",comp)])
        short={"MainExe":"WUTLINK.EXE","WlanDll":"WUTWL.DLL","Watch":"WATCH.PS1","Rules":"RULES.PS1","Portal":"PORTAL.PS1","DefaultProfile":"DEFAULT.JSN"}[key]
        add("File",[(key,comp,short+"|"+name,file.stat().st_size,VERSION+".0" if key=="MainExe" else None,None,512,index)])
    add("Icon",[("WutIcon.ico",m.Binary(str(stage/"WutLink.ico")))])
    add("Shortcut",[
        ("Menu","ProgramMenuFolder","WUTLINK|WUT Link 校园网助手","C_MainExe","[#MainExe]",None,"武理校园网助手",None,"WutIcon.ico",0,1,"INSTALLDIR"),
        ("AtLogon","StartupFolder","WUTLINK|WUT Link 校园网监控","C_MainExe","[#MainExe]","--startup","按当前用户的设置启动",None,"WutIcon.ico",0,7,"INSTALLDIR")])
    add("Registry",[("InstallLocation",-1,r"Software\WutLink\CampusAssistant","InstallDir","[INSTALLDIR]","C_MainExe")])
    add("Upgrade",[(UPGRADE,None,VERSION,None,1,None,"OLDPRODUCTS"),(UPGRADE,VERSION,None,None,2,None,"NEWERPRODUCT")])
    add("LaunchCondition",[("Installed OR NOT NEWERPRODUCT","请先卸载较高版本，或继续使用已安装的版本。"),
                           ("Installed OR VersionNT >= 603","请在 Windows 10 或 11 上运行。")])
    execute=[(name,condition,seq) for name,condition,seq in sequence.InstallExecuteSequence if name in {
        "FindRelatedProducts","CostInitialize","FileCost","CostFinalize","InstallValidate","InstallInitialize","ProcessComponents",
        "UnpublishFeatures","RemoveRegistryValues","RemoveShortcuts","RemoveFiles","RemoveFolders","CreateFolders","InstallFiles",
        "CreateShortcuts","WriteRegistryValues","RegisterUser","RegisterProduct","PublishFeatures","PublishProduct","InstallFinalize"}]
    add("InstallExecuteSequence",execute+[("LaunchConditions",None,350),("RemoveExistingProducts","OLDPRODUCTS",1510)])
    add("InstallUISequence",[("FindRelatedProducts",None,120),("LaunchConditions",None,200),("Welcome","NOT Installed",300),
        ("Maintenance","Installed AND NOT REMOVE AND NOT REINSTALL",310),("CostInitialize",None,800),("FileCost",None,900),
        ("CostFinalize",None,1000),("Progress",None,1250),("ExecuteAction",None,1300),("ExitDialog",None,-1),("UserExit",None,-2),("FatalError",None,-3)])
    add("AdminExecuteSequence",sequence.AdminExecuteSequence)
    wizard(db)
    cabfile=stage/"wutlink.cab"
    m.FCICreate(str(cabfile),cab.files)
    add("Media",[(1,cab.index,None,"#wutlink.cab",None,None)])
    db.execute("INSERT INTO \x60_Streams\x60 (\x60Name\x60,\x60Data\x60) VALUES (?,?)",("wutlink.cab",m.Binary(str(cabfile))))
    db.commit()
    return path


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="WutLink-MSI-") as staging:
        stage=Path(staging); compile_app(stage)
        for name in FILES.values():
            if not (stage/name).exists(): shutil.copyfile(str(ROOT/name),str(stage/name))
        result=package(stage); compile_setup(stage,result)
        bundle=stage/("WUT-Link-"+VERSION+"-Setup.zip")
        with zipfile.ZipFile(str(bundle),"w",compression=zipfile.ZIP_DEFLATED) as archive:
            for item in (stage/"WUT-Link-Setup.exe",result,HERE/"安装说明.txt"):
                archive.write(str(item),item.name)
        for item in (result,bundle):
            pending=ROOT/(item.name+"."+uuid.uuid4().hex+".tmp")
            try:
                shutil.copyfile(str(item),str(pending)); os.replace(str(pending),str(ROOT/item.name))
            finally:
                if pending.exists(): pending.unlink()
            print(item.name)
