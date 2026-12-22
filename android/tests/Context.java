package android.content;
public class Context {
 public Context getAssets(){return this;}
 public java.io.InputStream open(String name)throws Exception{return new java.io.FileInputStream(name);}
}
