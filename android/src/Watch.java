package id.deepfocus.mobile;
import android.accessibilityservice.AccessibilityService;
import android.content.*;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.widget.*;
import java.util.Locale;

public class Watch extends AccessibilityService {
 static volatile boolean live;
 static final String LAB="id.deepfocus.feedlab";
 static boolean lab(Context c,String pkg){
  return LAB.equals(pkg)&&c.getPackageManager().checkSignatures(pkg,c.getPackageName())==0;
 }
 final Handler h=new Handler(Looper.getMainLooper());
 WindowManager wm;
 View banner;
 TextView note;
 String current="";
 long last,warningEnd,sequence;
 int previous=-1,travel;
 boolean locked,inFeed;
 protected void onServiceConnected(){
  super.onServiceConnected();wm=(WindowManager)getSystemService(WINDOW_SERVICE);live=true;
  h.removeCallbacks(pulse);h.post(pulse);
 }
 void clear(){
  hide();inFeed=false;previous=-1;oldAnchor=0;travel=0;last=0;lastSeen=0;current="";
 }
 public void onInterrupt(){clear();}
 public void onDestroy(){live=false;h.removeCallbacksAndMessages(null);clear();super.onDestroy();}
 public boolean onUnbind(Intent intent){live=false;h.removeCallbacksAndMessages(null);clear();return super.onUnbind(intent);}
 boolean enabled(){return Focus.on(this)&&Focus.p(this).getBoolean("watch",true);}
 boolean supported(String pkg){
  switch(pkg){
   case "com.google.android.youtube":return Focus.p(this).getBoolean("youtube",true);
   case "com.instagram.android":return Focus.p(this).getBoolean("instagram",true);
   case "com.facebook.katana":return Focus.p(this).getBoolean("facebook",true);
   case "com.zhiliaoapp.musically":case "com.ss.android.ugc.trill":return Focus.p(this).getBoolean("tiktok",true);
   default:return lab(this,pkg);
  }
 }
 static String lower(CharSequence s){return s==null?"":s.toString().toLowerCase(Locale.ROOT);}
 static String id(AccessibilityNodeInfo n){return lower(n.getViewIdResourceName());}
 static boolean panel(String s){
  return s.matches(".*(comments?|komentar|live_chat|checkout|marketplace|shopping_cart|profile_grid|search_results|bottom_sheet|inbox_list).*");
 }
 // Never inspect nodes outside the supported package. No screenshots or text logs.
 int budget;
 boolean feed,excluded;
 int anchor,oldAnchor;
 long lastSeen;
 // Transient identity for pagers which expose no adapter index.
 void sample(AccessibilityNodeInfo node,String key){
  if(anchor!=0||!key.matches(".*:id/(reel_channel_name|reel_title|clips_caption|video_caption|author_name|desc|video_desc)$"))return;
  Rect rect=new Rect();node.getBoundsInScreen(rect);
  if(rect.centerY()>getResources().getDisplayMetrics().heightPixels*.92)return;
  String t=lower(node.getText());
  if(!t.isEmpty())anchor=t.hashCode();
 }
 void scan(AccessibilityNodeInfo n,int depth){
  if(n==null||depth>15||--budget<0||excluded||n.isPassword())return;
  if(n.isVisibleToUser()){
   String key=id(n);sample(n,key);
   if(panel(key)&&!n.isClickable()){excluded=true;return;}
   boolean selected=n.isSelected()||n.isChecked();
   if(selected||n.isHeading()){
    String desc=lower(n.getContentDescription());
    if(desc.isEmpty())desc=lower(n.getText());
    if(desc.matches("(shorts|reels|for you|untuk anda|untukmu)(,.*)?"))feed=true;
    if(desc.matches("(shop|toko|profile|profil|marketplace|komentar|comments|following|mengikuti)(,.*)?"))excluded=true;
   }
   if(key.matches(".*:id/(reel_watch_player|reel_player_page_container|reel_watch_sequence|shorts_player|clips_viewer_view_pager|clips_viewer_root|reels_viewer|reels_view_pager|for_you_feed).*"))feed=true;
  }
  for(int j=0;j<n.getChildCount()&&budget>0&&!excluded;j++){
   AccessibilityNodeInfo child=n.getChild(j);
   if(child!=null){scan(child,depth+1);child.recycle();}
  }
 }
 boolean surface(String pkg){
  excluded=false;
  AccessibilityNodeInfo r=getRootInActiveWindow();
  if(r==null)return false;
  try{
   if(!pkg.contentEquals(String.valueOf(r.getPackageName())))return false;
   anchor=0;feed=excluded=false;budget=140;scan(r,0);return feed&&!excluded;
  }finally{r.recycle();}
 }
 void leave(){
  if(!current.isEmpty()||Focus.count(this,"run")!=0)Focus.reset(this);
  clear();
 }
 public void onAccessibilityEvent(AccessibilityEvent e){
  try{handle(e);}catch(RuntimeException bad){clear();Focus.inc(this,"errors");}
 }
 void handle(AccessibilityEvent e){
  if(!enabled()){if(inFeed||banner!=null)clear();return;}
  String pkg=String.valueOf(e.getPackageName());
  int type=e.getEventType();
  if(!supported(pkg)){
   if(type==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED){
    if(pkg.equals(getPackageName())&&banner!=null&&!String.valueOf(e.getClassName()).equals(Main.class.getName()))return;
    leave();
   }
   return;
  }
  long now=Focus.now();
  SharedPreferences p=Focus.p(this);
  if(sequence!=p.getLong("end",0)){clear();sequence=p.getLong("end",0);}
  if(!pkg.equals(current)){if(!pkg.equals(p.getString("feed","")))Focus.reset(this);clear();current=pkg;}
  if(type==AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED&&now-lastSeen<300)return;
  lastSeen=now;
  if(!surface(pkg)){
   if(excluded||type==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||type==AccessibilityEvent.TYPE_VIEW_SCROLLED)leave();
   else if(inFeed&&banner!=null)hide();
   return;
  }
  inFeed=true;
  if(p.getLong("lock",0)>now){show(true);return;}
  if(locked)hide();
  if(type!=AccessibilityEvent.TYPE_VIEW_SCROLLED){
   if(anchor!=0&&(oldAnchor==0||now-last>1400))oldAnchor=anchor;
   return;
  }
  AccessibilityNodeInfo src=e.getSource();
  if(src==null)return;
  Rect r=new Rect();boolean bad;
  try{
   src.getBoundsInScreen(r);bad=panel(id(src))||src.isEditable()||!src.isVisibleToUser();
  }finally{src.recycle();}
  android.util.DisplayMetrics dm=getResources().getDisplayMetrics();
  if(bad||r.height()<dm.heightPixels*.52||r.width()<dm.widthPixels*.62)return;
  int dy=e.getScrollDeltaY(),index=e.getFromIndex();
  if(dy==0||dy==Integer.MIN_VALUE||Math.abs((long)e.getScrollDeltaX())>Math.abs((long)dy))return;
  if(now-last>1400)travel=0;
  last=now;
  travel+=Math.max(-r.height(),Math.min(dy,r.height()));
  boolean indexed=index>=0&&index==e.getToIndex()&&e.getItemCount()>1;
  if(indexed&&previous==index){travel=0;return;}
  boolean changed=oldAnchor!=0&&anchor!=0&&oldAnchor!=anchor;
  if(oldAnchor==0)oldAnchor=anchor;
  if((!indexed&&!changed)||Math.abs(travel)<r.height()*.45){
   if(indexed&&previous<0)previous=index;
   return;
  }
  oldAnchor=anchor;previous=index;travel=0;
  int count=Focus.move(this,pkg);
  if(count==4){warningEnd=now+12000;show(false);}
  if(count>=6&&p.getBoolean("restrict",true))show(true);
 }
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 void show(boolean block){
  if(banner!=null&&locked==block)return;
  hide();locked=block;
  LinearLayout a=new LinearLayout(this);a.setOrientation(1);a.setGravity(Gravity.CENTER);
  a.setBackgroundColor(block?0xff073f3b:0xfa073f3b);a.setPadding(dp(18),dp(16),dp(18),dp(20));
  note=new TextView(this);note.setTextSize(18);note.setTextColor(Color.WHITE);note.setGravity(Gravity.CENTER);
  note.setText(block?"DeepFocus • Jeda feed":"Sudah 4 perpindahan. Kembali fokus?");
  a.addView(note);
  Button exit=new Button(this);exit.setAllCaps(false);exit.setText("Kembali ke beranda");
  exit.setOnClickListener(v->{leave();performGlobalAction(GLOBAL_ACTION_HOME);});a.addView(exit);
  Button more=new Button(this);more.setAllCaps(false);more.setText(block?"Batalkan jeda":"Lanjut");
  more.setOnClickListener(v->{if(locked){Focus.p(this).edit().putLong("lock",0).apply();Focus.inc(this,"override");}hide();});a.addView(more);
  WindowManager.LayoutParams lp=new WindowManager.LayoutParams(-1,block?-1:-2,
    WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT);
  lp.gravity=Gravity.BOTTOM;
  wm.addView(a,lp);banner=a;
 }
 void hide(){
  if(banner!=null){try{wm.removeViewImmediate(banner);}catch(IllegalArgumentException ignored){}banner=null;}
  locked=false;
 }
 final Runnable pulse=new Runnable(){public void run(){
  try{
   if(!enabled()){if(inFeed||banner!=null)clear();}
   else if(banner!=null){
    long left=Math.min(Focus.remaining(Watch.this),Focus.p(Watch.this).getLong("lock",0)-Focus.now());
    if((locked?left<=0:Focus.now()>=warningEnd)||!surface(current))hide();
    else if(locked)note.setText("DeepFocus • Jeda feed\n"+((left+999)/1000)+" detik");
   }
  }catch(RuntimeException bad){hide();}
  h.postDelayed(this,banner==null?2000:500);
 }};
}
