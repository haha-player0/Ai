package id.deepfocus.mobile;
import android.content.Context;
import android.util.Base64;
import org.json.*;
import java.util.*;
import java.util.zip.InflaterInputStream;
import java.io.*;
import java.util.regex.*;
import java.nio.charset.StandardCharsets;

final class Urgency {
 static final Pattern IMPORTANT=Pattern.compile("\\b(urgent|asap|emergency|darurat|penting|mendesak|segera|sekarang|menit|minutes?|detik|kritis|pingsan|sesak|ambulans|terjebak|kecelakaan|terluka|igd|otp|verifikasi|kode|password|pin|akun|keamanan|transaksi|pembayaran|tagihan|pesanan|paket|kurir|driver|refund|panggilan|telepon|rapat|ujian|deadline|penipuan|sekolah|rumah sakit|bahaya|kebakaran|transfer|order|payment|delivery|security|login|cancelled|fraud)\\b");
 static final Pattern PROMO=Pattern.compile("\\b(diskon|promo|promosi|flash sale|voucher|cashback|gratis ongkir|discount|kupon|obral)\\b");
 static final Pattern WORD=Pattern.compile("[\\p{L}\\p{N}_]+");
 JSONObject base,groups;
 Set<String> en,stop;
 Model local,foreign;
 static Set<String> set(JSONArray a)throws Exception{
  Set<String> s=new HashSet<>();for(int j=0;j<a.length();j++)s.add(a.getString(j));return s;
 }
 Urgency(Context c)throws Exception{
  ByteArrayOutputStream b=new ByteArrayOutputStream();
  try(InputStream in=c.getAssets().open("attention.json")){
   byte[] buf=new byte[4096];int n;while((n=in.read(buf))>0)b.write(buf,0,n);
  }
  JSONObject root=new JSONObject(b.toString("UTF-8"));
  base=root.getJSONObject("base");groups=root.getJSONObject("groups");en=set(root.getJSONArray("en"));stop=set(root.getJSONArray("stop"));
  JSONObject specs=root.getJSONObject("specs");
  local=new Model(specs.getJSONObject("indonesia"));foreign=new Model(specs.getJSONObject("pesan"));
 }
 String encode(String raw)throws Exception{
  String s=raw.replaceAll("https?://\\S+|www\\.\\S+|\\S+@\\S+|@[\\w.]+|\\b[\\w.-]+\\.(?:com|id|net|org|io|co|edu)(?:/\\S*)?"," tautan ")
   .replaceAll("\\b(?:[01]?\\d|2[0-3])[:.]\\d{2}\\b"," penandajam ").replaceAll("\\+?\\d[\\d -]{5,}\\d|\\d+"," angka ");
  Matcher mat=WORD.matcher(s);List<String> words=new ArrayList<>();
  while(mat.find())words.add(base.optString(mat.group(),mat.group()));
  words=new ArrayList<>(Arrays.asList(String.join(" ",words).replace("hari ini","hariini").split(" ")));words.removeAll(stop);
  String body=String.join(" ",words);Set<String> tags=new TreeSet<>();
  for(Iterator<String> it=groups.keys();it.hasNext();){
   String k=it.next();for(String w:groups.getString(k).split(" "))if(words.contains(w)){tags.add(k);break;}
  }
  if(body.matches(".*\\b(tidak|bukan|belum|jangan|ga|nggak|gak) (terlalu )?(urgent|mendesak|darurat|perlu buru|usah buru)\\b.*")){tags.remove("critical");tags.add("later");}
  if(body.matches(".*\\b(angka (menit|detik|mnt|menitlagi)|sebentar lagi|last call|bentar lagi)\\b.*"))tags.add("critical");
  if(tags.contains("campaign"))tags.remove("critical");
  String cues=tags.isEmpty()?"":"cue"+String.join(" cue",tags);
  return (body+" "+cues+" "+cues).trim();
 }
 static int hash(String word,int width){
  byte[] b=word.getBytes(StandardCharsets.UTF_8);int h=0;
  for(int i=0;i<b.length;i+=4){
   int k=0;for(int j=0;j<4&&j+i<b.length;j++)k|=(b[i+j]&255)<<(8*j);
   h^=Integer.rotateLeft(k*0xcc9e2d51,15)*0x1b873593;
   if(i+3<b.length)h=Integer.rotateLeft(h,13)*5+0xe6546b64;
  }
  h^=b.length;h=(h^(h>>>16))*0x85ebca6b;h=(h^(h>>>13))*0xc2b2ae35;
  return (int)(Math.abs((long)(h^(h>>>16)))%width);
 }
 static double[] unpack(JSONArray a,int size)throws Exception{
  double[] out=new double[size];double scale=a.getDouble(1);
  try(InputStream z=new InflaterInputStream(new ByteArrayInputStream(Base64.decode(a.getString(2),Base64.DEFAULT)))){
   for(int i=0;i<size;i++){int b=z.read();if(b<0)throw new EOFException();out[i]=(byte)b*scale;}
   if(z.read()!=-1)throw new IOException();
  }
  return out;
 }
 static class Model {
  int w;double[] idf,coef,bias;double temp,cut;
  Model(JSONObject a)throws Exception{
   w=a.getInt("width");idf=unpack(a.getJSONArray("idf"),2*w);coef=unpack(a.getJSONArray("coef"),6*w);
   bias=new double[3];for(int i=0;i<3;i++)bias[i]=a.getJSONArray("bias").getDouble(i);
   temp=a.getDouble("temp");cut=a.getDouble("cutoff");
  }
  int predict(String s){
   double[] x=new double[2*w],norm=new double[2],y=bias.clone();
   String prev=null;
   for(String token:s.split("\\s+")){
    if(token.length()>1){x[hash(token,w)]++;if(prev!=null)x[hash(prev+" "+token,w)]++;prev=token;}
    String t=" "+token+" ";
    for(int n=3;n<=5;n++){
     for(int i=0;i<=Math.max(0,t.length()-n);i++)x[w+hash(t.substring(i,Math.min(i+n,t.length())),w)]++;
     if(n>=t.length())break;
    }
   }
   for(int i=0;i<x.length;i++)if(x[i]>0){x[i]=Math.log1p(x[i])*idf[i];norm[i/w]+=x[i]*x[i];}
   for(int i=0;i<x.length;i++)if(x[i]!=0)for(int k=0;k<3;k++)y[k]+=coef[k*x.length+i]*x[i]*(i>=w?.65:1)/Math.sqrt(norm[i/w]);
   double sum=0;for(int k=0;k<3;k++){y[k]=Math.exp(y[k]/temp);sum+=y[k];}
   if(y[0]/sum>=cut||y[0]>=Math.max(y[1],y[2]))return 0;
   return y[2]/sum>=.80?2:1;
  }
 }
 int classify(String raw)throws Exception{
  if(IMPORTANT.matcher(raw).find())return 0;
  String s=encode(raw);
  if(s.isEmpty())return 1;
  Set<String> words=new HashSet<>(Arrays.asList(s.split(" ")));words.retainAll(en);
  return (words.size()>=2?foreign:local).predict(s);
 }
}
