package id.deepfocus.mobile;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;
import java.util.Locale;

public class Main extends Activity {
 final int ink=0xff103c38, green=0xff006b59, muted=0xff476863, mint=0xffd6f6df, fog=0xffeff6f2;
 SharedPreferences p;
 LinearLayout root;
 TextView clock,state,stats,access,notify,progress;
 Button start,pause;
 Handler timer=new Handler(Looper.getMainLooper());
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 GradientDrawable shape(int color,int radius){
  GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;
 }
 <T extends View> T add(LinearLayout parent,T v,int margin){
  LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(margin);parent.addView(v,lp);return v;
 }
 LinearLayout card(int color){
  LinearLayout a=add(root,new LinearLayout(this),14);a.setOrientation(1);a.setPadding(dp(18),dp(16),dp(18),dp(16));a.setBackground(shape(color,22));return a;
 }
 TextView text(LinearLayout a,String s,int size,int color,boolean bold){
  TextView t=add(a,new TextView(this),4);t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setLineSpacing(dp(2),1);
  if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);return t;
 }
 Button button(LinearLayout a,String s,boolean dark,Runnable r){
  Button b=add(a,new Button(this),10);b.setText(s);b.setAllCaps(false);b.setTextSize(15);b.setTextColor(dark?Color.WHITE:ink);
  b.setBackground(shape(dark?green:mint,14));b.setOnClickListener(v->r.run());return b;
 }
 void option(LinearLayout a,String caption,String key,boolean value){
  Switch sw=add(a,new Switch(this),8);sw.setText(caption);sw.setTextColor(ink);sw.setTextSize(15);sw.setMinHeight(dp(48));sw.setSwitchPadding(dp(10));
  sw.setChecked(p.getBoolean(key,value));sw.setOnCheckedChangeListener((v,b)->{
   p.edit().putBoolean(key,b).apply();
   if(!b&&(key.equals("watch")||key.equals("restrict"))){Focus.reset(this);p.edit().putLong("lock",0).apply();}
   update();
  });
 }
 void settings(boolean feed){
  String info=feed?"Aksesibilitas dapat membaca layar. Saat fokus aktif, DeepFocus memeriksa penanda feed dan peristiwa scroll di aplikasi yang didukung. Pengingat atau jeda muncul di atas feed.":"Akses notifikasi memungkinkan pembacaan notifikasi perangkat. Saat fokus aktif, judul dan teks dianalisis lokal untuk menilai urgensi. Penundaan promo harus diaktifkan terpisah.";
  new AlertDialog.Builder(this).setTitle(feed?"Izin pemantauan":"Izin notifikasi").setMessage(info+" Tidak ada isi yang disimpan atau dikirim. Pilih DeepFocus di Pengaturan. Izin dapat dicabut di sana.")
   .setNegativeButton("Batal",null).setPositiveButton("Buka pengaturan",(d,w)->{
    try{startActivity(new Intent(feed?Settings.ACTION_ACCESSIBILITY_SETTINGS:Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));}
    catch(ActivityNotFoundException e){startActivity(new Intent(Settings.ACTION_SETTINGS));}
   }).show();
 }
 protected void onCreate(Bundle b){
  super.onCreate(b);p=Focus.p(this);
  getWindow().setStatusBarColor(fog);getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
  ScrollView sc=new ScrollView(this);sc.setBackgroundColor(fog);sc.setFitsSystemWindows(true);
  root=new LinearLayout(this);root.setOrientation(1);root.setPadding(dp(18),dp(16),dp(18),dp(40));sc.addView(root);
  text(root,"DeepFocus",27,ink,true);
  text(root,"Fokus di perangkat  •  Beta Android",14,muted,false);
  LinearLayout a=card(ink);
  state=text(a,"",15,mint,true);clock=text(a,"",45,Color.WHITE,true);
  progress=text(a,"",14,Color.WHITE,false);
  start=button(a,"Mulai fokus",false,()->{
   if(Focus.remaining(this)>0){Focus.session(this,0);update();return;}
   if(!(Watch.live&&p.getBoolean("watch",true))&&!(Inbox.live&&p.getBoolean("inbox",true))){
    Toast.makeText(this,"Aktifkan fitur dan izinkan setidaknya satu layanan di bawah.",Toast.LENGTH_LONG).show();return;
   }
   Focus.session(this,p.getInt("minutes",25)*60000L);update();
  });
  pause=button(a,"Istirahat 5 menit",false,()->{
   Focus.reset(this);p.edit().putLong("lock",0).putLong("pause",Focus.on(this)?Focus.now()+300000:0).apply();update();
  });
  LinearLayout opts=card(Color.WHITE);
  text(opts,"Pengaturan fokus",19,ink,true);
  button(opts,"Durasi sesi berikutnya",false,()->new AlertDialog.Builder(this).setTitle("Durasi fokus").setItems(new String[]{"15 menit","25 menit","50 menit","90 menit"},(d,i)->{
   p.edit().putInt("minutes",new int[]{15,25,50,90}[i]).apply();update();
  }).show());
  option(opts,"Pantau video pendek","watch",true);
  button(opts,"Pilih aplikasi video",false,()->{
   String[] keys={"youtube","instagram","facebook","tiktok"};
   boolean[] checked=new boolean[keys.length];
   for(int j=0;j<keys.length;j++)checked[j]=p.getBoolean(keys[j],true);
   new AlertDialog.Builder(this).setTitle("Pantau saat fokus").setMultiChoiceItems(new String[]{"YouTube Shorts","Instagram Reels","Facebook Reels","TikTok For You"},checked,(d,j,v)->checked[j]=v)
     .setPositiveButton("Simpan",(d,w)->{SharedPreferences.Editor ed=p.edit();for(int j=0;j<keys.length;j++)ed.putBoolean(keys[j],checked[j]);ed.apply();Focus.reset(this);})
     .setNegativeButton("Batal",null).show();
  });
  option(opts,"Jeda feed setelah 6 perpindahan","restrict",true);
  text(opts,"Peringatan pada perpindahan ke-4. Jeda berlangsung 2 menit dan bisa dibatalkan. Mendukung tampilan tertentu di Shorts, Reels dan TikTok.",14,muted,false);
  access=button(opts,"",true,()->settings(true));
  LinearLayout n=card(Color.WHITE);
  text(n,"Notifikasi",19,ink,true);
  option(n,"Nilai urgensi otomatis","inbox",true);
  option(n,"Tunda promo yang dikenali","snooze",false);
  text(n,"Hanya promo berisiko rendah dari Shopee, Tokopedia dan Lazada. Maksimal 5 menit, juga saat fokus dihentikan lebih awal. Suara awal bisa tetap terdengar.",14,muted,false);
  notify=button(n,"",true,()->settings(false));
  LinearLayout totals=card(Color.WHITE);
  text(totals,"Sejak reset terakhir",19,ink,true);stats=text(totals,"",15,ink,false);
  text(totals,"Tanpa internet. Hanya pengaturan, hitungan dan status sesi lokal. Izin Android tetap dikelola lewat Pengaturan.",14,muted,false);
  button(totals,"Hapus data lokal",false,()->new AlertDialog.Builder(this).setTitle("Hapus data dan akhiri fokus?").setMessage("Ringkasan dan pengaturan dihapus. Notifikasi yang sudah ditunda mengikuti timer Android.").setNegativeButton("Batal",null)
   .setPositiveButton("Hapus",(d,w)->{p.edit().clear().apply();recreate();}).show());
  setContentView(sc);
 }
 void update(){
  long left=Focus.remaining(this),now=Focus.now();
  boolean active=left>0,rest=active&&p.getLong("pause",0)>now;
  long t=active?(left+999)/1000:p.getInt("minutes",25)*60;
  clock.setText(String.format(Locale.ROOT,"%02d:%02d",t/60,t%60));
  boolean w=p.getBoolean("watch",true)&&Watch.live,i=p.getBoolean("inbox",true)&&Inbox.live;
  state.setText(!active?"Siap untuk fokus":rest?"Istirahat · timer tetap berjalan":!w&&!i?"Pemantauan tidak terhubung":"Fokus aktif");
  progress.setText(active&&!rest&&w?"Perpindahan beruntun  ·  "+Focus.count(this,"run"):"Video  ·  "+(w?"Siap":"Nonaktif")+"     Notifikasi  ·  "+(i?"Siap":"Nonaktif"));
  start.setText(active?"Akhiri fokus":"Mulai fokus");
  pause.setVisibility(active?View.VISIBLE:View.GONE);pause.setText(rest?"Lanjut fokus":"Istirahat 5 menit");
  access.setText(Watch.live?"Aksesibilitas terhubung  ›":"Izinkan aksesibilitas  ›");
  notify.setText(Inbox.live?"Notifikasi terhubung  ›":"Izinkan akses notifikasi  ›");
  stats.setText(Focus.count(this,"moves")+" perpindahan  ·  "+Focus.count(this,"warn")+" peringatan\n"+Focus.count(this,"locks")+" jeda feed  ·  "+Focus.count(this,"override")+" dibatalkan\n"+Focus.count(this,"total")+" notifikasi  ·  "+Focus.count(this,"urgent")+" mendesak\n"+Focus.count(this,"low")+" prioritas rendah  ·  "+Focus.count(this,"held")+" ditunda\n"+Focus.count(this,"errors")+" kegagalan layanan");
 }
 final Runnable tick=new Runnable(){public void run(){update();timer.postDelayed(this,1000);}};
 protected void onResume(){super.onResume();tick.run();}
 protected void onPause(){timer.removeCallbacks(tick);super.onPause();}
}
