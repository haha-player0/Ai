package id.deepfocus.mobile;
import android.app.*;
import android.content.*;
import android.os.*;
import android.service.notification.*;
import java.util.*;

public class Inbox extends NotificationListenerService {
 static volatile boolean live;
 final LinkedHashSet<String> recent=new LinkedHashSet<>();
 Urgency model;
 public void onListenerConnected(){live=true;}
 public void onListenerDisconnected(){live=false;requestRebind(new ComponentName(this,Inbox.class));}
 public void onDestroy(){live=false;super.onDestroy();}
 static boolean shop(Context c,String name){
  return "com.shopee.id".equals(name)||"com.tokopedia.tkpd".equals(name)||"com.lazada.android".equals(name)||Watch.lab(c,name);
 }
 public void onNotificationPosted(StatusBarNotification s,RankingMap ranks){
  SharedPreferences p=Focus.p(this);
  if(!Focus.on(this)||!p.getBoolean("inbox",true)||s==null)return;
  Notification n=s.getNotification();
  if(n==null||s.isOngoing()||(n.flags&Notification.FLAG_GROUP_SUMMARY)!=0)return;
  String id=s.getKey()+"@"+s.getPostTime();
  if(!recent.add(id))return;
  if(recent.size()>256)recent.remove(recent.iterator().next());
  Focus.inc(this,"total");
  try{
   String cat=n.category;
   if("call".equals(cat)||"alarm".equals(cat)||"emergency".equals(cat)||n.fullScreenIntent!=null){
    Focus.inc(this,"urgent");return;
   }
   if(model==null)model=new Urgency(this);
   Bundle b=n.extras;
   String text=(b.getCharSequence(Notification.EXTRA_TITLE,"")+" "+b.getCharSequence(Notification.EXTRA_TEXT,"")+" "+b.getCharSequence(Notification.EXTRA_BIG_TEXT,"")).trim().toLowerCase(Locale.ROOT);
   if(text.isEmpty()||text.length()>1200)return;
   int label=model.classify(text);
   if(label==0){Focus.inc(this,"urgent");return;}
   if(label!=2)return;
   Focus.inc(this,"low");
   if(!p.getBoolean("snooze",false)||!shop(this,s.getPackageName())||!s.isClearable()||
      !(cat==null||"promo".equals(cat)||"recommendation".equals(cat))||
      !Urgency.PROMO.matcher(text).find()||n.actions!=null&&n.actions.length>0)return;
   Ranking r=new Ranking();
   if(ranks==null||!ranks.getRanking(s.getKey(),r)||r.getImportance()>=NotificationManager.IMPORTANCE_HIGH||
      r.getUserSentiment()==Ranking.USER_SENTIMENT_POSITIVE||r.getChannel()==null||r.getChannel().canBypassDnd())return;
   long delay=Math.min(300000,Focus.remaining(this));
   String tag=s.getPackageName();
   if((p.getInt("snoozeBoot",-1)==Focus.boot(this)&&p.getLong("once."+tag,0)>Focus.now())||delay<1000)return;
   snoozeNotification(s.getKey(),delay);
   p.edit().putInt("snoozeBoot",Focus.boot(this)).putLong("once."+tag,Focus.now()+delay+60000).apply();
   Focus.inc(this,"held");
  }catch(Exception ignored){Focus.inc(this,"errors");}
 }
}
