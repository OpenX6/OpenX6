using System;
using System.Collections.Generic;
using System.Reflection;
internal static class DesktopLanguageSmoke {
 static void Equal(string got,string expected) { if(got!=expected)throw new Exception("Expected: "+expected+"; got: "+got); }
 public static void Main() {
  var language=new DesktopLanguage();
  var flag=typeof(DesktopLanguage).GetField("<IsChinese>k__BackingField",BindingFlags.Instance|BindingFlags.NonPublic);
  var chinese=(Dictionary<string,string>)typeof(DesktopLanguage).GetField("Chinese",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
  var workers=(Dictionary<string,string>)typeof(DesktopLanguage).GetField("WorkerMessages",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
  foreach(var row in chinese) {
   flag.SetValue(language,false);Equal(language.Text(row.Key),row.Key);
   flag.SetValue(language,true);Equal(language.Text(row.Key),row.Value);
  }
  foreach(var row in workers) {
   flag.SetValue(language,false);Equal(language.Text(row.Key),row.Value);
   flag.SetValue(language,true);Equal(language.Text(row.Key),language.Text(row.Value));
  }
  flag.SetValue(language,false);
  Equal(language.Text("Verified local copy"),"Verified local copy");
  Equal(language.Text("Verified local copy: C:\\output"),"Verified local copy: C:\\output");
  Equal(language.Text("通过 Wi-Fi 安装"),"Install via Wi-Fi");
  flag.SetValue(language,true);
  Equal(language.Text("Verified local copy"),"已在电脑上保存并校验");
  Equal(language.Text("Verified local copy: C:\\output"),"已在电脑上保存并校验：C:\\output");
  Console.WriteLine("PASS: "+chinese.Count+" bilingual strings, "+workers.Count+" worker aliases and dynamic-prefix cases; no preference writes.");
 }
}
