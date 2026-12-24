package com.jagx.lasustudy;
import android.app.Activity;import android.os.Bundle;import android.webkit.WebView;import android.webkit.WebSettings;import android.webkit.WebViewClient;import android.graphics.Color;
public class MainActivity extends Activity { private WebView web;
@Override public void onCreate(Bundle b){super.onCreate(b);getWindow().setStatusBarColor(Color.rgb(10,16,32));getWindow().setNavigationBarColor(Color.rgb(10,16,32));web=new WebView(this);web.setBackgroundColor(Color.rgb(8,13,25));WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setDatabaseEnabled(true);s.setAllowFileAccess(true);s.setAllowContentAccess(true);web.setWebViewClient(new WebViewClient());setContentView(web);if(b==null)web.loadUrl("file:///android_asset/index.html");else web.restoreState(b);}
@Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);web.saveState(b);}
@Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}}
