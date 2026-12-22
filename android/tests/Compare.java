package id.deepfocus.mobile;
import java.io.*;
import java.util.*;
public class Compare {
 public static void main(String[] args)throws Exception{
  Urgency model=new Urgency(new android.content.Context());
  try(BufferedReader input=new BufferedReader(new InputStreamReader(System.in))){
   String line;
   while((line=input.readLine())!=null){
    String raw=line.toLowerCase(Locale.ROOT);
    String s=model.encode(raw);
    Set<String> words=new HashSet<>(Arrays.asList(s.split(" ")));words.retainAll(model.en);
    int n=(words.size()>=2?model.foreign:model.local).predict(s);
    System.out.println(n+" "+model.classify(raw));
   }
  }
 }
}
