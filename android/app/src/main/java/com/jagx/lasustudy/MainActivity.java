package com.jagx.lasustudy;
import android.app.Activity;import android.os.Bundle;import android.webkit.WebView;import android.webkit.WebSettings;import android.webkit.WebViewClient;import android.webkit.WebResourceRequest;import android.webkit.WebResourceError;import android.graphics.Color;
public class MainActivity extends Activity {
 private WebView web; private boolean offlineFallback=false;
 private static final String HOME="https://lasu-first-semester-study-hub.vercel.app/";
 @Override public void onCreate(Bundle b){super.onCreate(b);getWindow().setStatusBarColor(Color.rgb(10,16,32));getWindow().setNavigationBarColor(Color.rgb(10,16,32));web=new WebView(this);web.setBackgroundColor(Color.rgb(8,13,25));WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setDatabaseEnabled(true);s.setAllowFileAccess(true);s.setAllowContentAccess(true);s.setLoadsImagesAutomatically(true);web.setWebViewClient(new WebViewClient(){
  @Override public void onReceivedError(WebView v,WebResourceRequest req,WebResourceError err){super.onReceivedError(v,req,err);if(req.isForMainFrame()&&!offlineFallback){offlineFallback=true;v.loadUrl("file:///android_asset/index.html");}}
 });setContentView(web);if(b!=null&&web.restoreState(b)!=null){}else web.loadUrl(HOME);}
 @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);web.saveState(b);}
 @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
}