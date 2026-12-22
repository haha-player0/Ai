package id.deepfocus.feedlab;
import android.app.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.widget.*;
import android.graphics.Color;
public class Lab extends Activity {
 int page=0;
 TextView header;
 Card card;
 NotificationManager manager;
 class Card extends TextView {
  float start;
  Card(){super(Lab.this);setClickable(true);setGravity(Gravity.CENTER);setTextColor(Color.WHITE);setTextSize(24);render();}
  void render(){setText("FeedLab  /  "+(page+1)+"\n\nGeser ke atas");setBackgroundColor(page%2==0?0xff094b50:0xff164270);}
  public boolean onTouchEvent(MotionEvent e){
   if(e.getAction()==MotionEvent.ACTION_DOWN)start=e.getY();
   if(e.getAction()==MotionEvent.ACTION_UP&&Math.abs(start-e.getY())>90){
    int d=start>e.getY()?1:-1;
    if(page+d<0||page+d>=50)return true;
    page+=d;render();
    AccessibilityEvent a=AccessibilityEvent.obtain(AccessibilityEvent.TYPE_VIEW_SCROLLED);
    a.setFromIndex(page);a.setToIndex(page);a.setItemCount(50);a.setScrollY(page*getHeight());
    a.setScrollDeltaY(d*getHeight());a.setMaxScrollY(49*getHeight());a.setScrollable(true);
    sendAccessibilityEventUnchecked(a);
   }
   return true;
  }
 }
 void post(boolean urgent){
  Notification n=new Notification.Builder(this,"lab")
   .setContentTitle(urgent?"Keluarga":"Promo")
   .setContentText(urgent?"Darurat, telepon sekarang":"Flash sale diskon 90% voucher cashback gratis ongkir beli sekarang".replace(" sekarang",""))
   .setCategory(urgent?Notification.CATEGORY_MESSAGE:Notification.CATEGORY_PROMO)
   .setSmallIcon(android.R.drawable.ic_dialog_info).build();
  manager.notify(urgent?110:120,n);
 }
 void button(LinearLayout parent,String title,Runnable cb){
  Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setOnClickListener(v->cb.run());
  parent.addView(b,new LinearLayout.LayoutParams(0,-2,1));
 }
 protected void onCreate(Bundle b){
  super.onCreate(b);manager=getSystemService(NotificationManager.class);
  manager.createNotificationChannel(new NotificationChannel("lab","Uji",NotificationManager.IMPORTANCE_DEFAULT));
  LinearLayout all=new LinearLayout(this);all.setOrientation(1);all.setFitsSystemWindows(true);
  header=new TextView(this);header.setText("Shorts");header.setTextSize(22);header.setGravity(Gravity.CENTER);
  header.setSelected(true);header.setAccessibilityHeading(true);
  all.addView(header,-1,80);card=new Card();all.addView(card,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout row=new LinearLayout(this);all.addView(row);
  button(row,"Feed / toko",()->header.setText(header.getText().equals("Shorts")?"Marketplace":"Shorts"));
  button(row,"Autoplay",()->{page++;card.render();card.sendAccessibilityEvent(AccessibilityEvent.TYPE_VIEW_SELECTED);});
  LinearLayout msgs=new LinearLayout(this);all.addView(msgs);
  button(msgs,"Darurat",()->post(true));button(msgs,"Promo",()->post(false));
  setContentView(all);
 }
}
