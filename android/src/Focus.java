package id.deepfocus.mobile;
import android.content.*;
import android.os.SystemClock;
import android.provider.Settings;

final class Focus {
 static long now(){return SystemClock.elapsedRealtime();}
 static SharedPreferences p(Context c){return c.getSharedPreferences("focus",0);}
 static int boot(Context c){return Settings.Global.getInt(c.getContentResolver(),Settings.Global.BOOT_COUNT,-1);}
 static long remaining(Context c){
  SharedPreferences p=p(c);
  if(p.getInt("boot",-2)!=boot(c))return 0;
  return Math.max(0,p.getLong("end",0)-now());
 }
 static boolean on(Context c){return remaining(c)>0&&p(c).getLong("pause",0)<=now();}
 static void session(Context c,long duration){
  p(c).edit().putInt("boot",boot(c)).putLong("end",duration>0?now()+duration:0)
    .putLong("pause",0).putLong("lock",0).putInt("run",0).putString("feed","").apply();
 }
 static int count(Context c,String key){return p(c).getInt(key,0);}
 static void inc(Context c,String key){p(c).edit().putInt(key,count(c,key)+1).apply();}
 static void reset(Context c){p(c).edit().putInt("run",0).putString("feed","").apply();}
 static int move(Context c,String pkg){
  SharedPreferences p=p(c);
  int n=(pkg.equals(p.getString("feed",""))?count(c,"run"):0)+1;
  p.edit().putInt("run",n).putString("feed",pkg).apply();
  inc(c,"moves");
  if(n==4)inc(c,"warn");
  if(n>=6&&p.getBoolean("restrict",true)){
   p.edit().putLong("lock",now()+120000).apply();
   inc(c,"locks");reset(c);
  }
  return n;
 }
}
