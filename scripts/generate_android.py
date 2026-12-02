#!/usr/bin/env python3
"""Generate the standalone Java Android project from the version-controlled web game.

The APK bundles the app's HTML (no browser dependency), and HTTPS requests go to
the separate Supabase project. Do not put an owner password into this repository.
"""
from pathlib import Path

FILES = {
"settings.gradle": """pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = 'GoldenSnake'
include ':app'
""",
"build.gradle": """plugins {
    id 'com.android.application' version '8.7.3' apply false
}
""",
"gradle.properties": """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
""",
"app/build.gradle": """plugins { id 'com.android.application' }

android {
    namespace 'com.goldensnake.duo'
    compileSdk 35
    defaultConfig {
        applicationId 'com.goldensnake.duo'
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName '1.0'
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}
tasks.withType(JavaCompile).configureEach { options.encoding = 'UTF-8' }
""",
"app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET"/>
    <application android:allowBackup="false"
        android:label="@string/app_name"
        android:icon="@drawable/ic_launcher"
        android:theme="@style/AppTheme"
        android:usesCleartextTraffic="false"
        android:supportsRtl="true">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.VIEW"/>
                <category android:name="android.intent.category.DEFAULT"/>
                <category android:name="android.intent.category.BROWSABLE"/>
                <data android:scheme="goldensnake" android:host="join"/>
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
"app/src/main/res/values/styles.xml": """<?xml version="1.0" encoding="utf-8"?>
<resources>
  <style name="AppTheme" parent="android:style/Theme.Material.NoActionBar">
    <item name="android:colorAccent">#E5C27A</item>
    <item name="android:statusBarColor">#11100D</item>
    <item name="android:navigationBarColor">#11100D</item>
    <item name="android:windowLightStatusBar">false</item>
    <item name="android:windowLightNavigationBar">false</item>
  </style>
</resources>
""",
"app/src/main/res/values/strings.xml": """<?xml version="1.0" encoding="utf-8"?>
<resources><string name="app_name">GOLDEN SNAKE</string></resources>
""",
"app/src/main/res/drawable/ic_launcher.xml": """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
  <path android:fillColor="#14110E" android:pathData="M0,0h108v108h-108z"/>
  <path android:pathData="M24,30 C39,13 73,16 80,36 C86,53 29,55 29,75 C30,89 70,91 83,75"
        android:strokeColor="#E5C27A" android:strokeWidth="6"
        android:strokeLineCap="round" android:fillColor="#00000000"/>
  <path android:fillColor="#E5C27A" android:pathData="M77,22 L91,34 L76,44 L76,35 L69,29z"/>
  <path android:fillColor="#FFF2CD" android:pathData="M83,29a2,2 0,1 0,4 0a2,2 0,1 0,-4 0"/>
</vector>
""",
"app/src/main/java/com/goldensnake/duo/MainActivity.java": r'''package com.goldensnake.duo;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.JsResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
    private static final int REQUEST_IMAGE = 401;
    private WebView webView;
    private ValueCallback<Uri[]> pendingImage;

    @SuppressLint({"SetJavaScriptEnabled", "JavascriptInterface"})
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.rgb(17,16,13));
        getWindow().setNavigationBarColor(Color.rgb(17,16,13));
        webView = new WebView(this);
        webView.setBackgroundColor(Color.rgb(17,16,13));
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        webView.addJavascriptInterface(new NativeBridge(), "NativeBridge");
        webView.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if ("appassets.androidplatform.net".equals(uri.getHost())) return false;
                String scheme = uri.getScheme();
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                    catch (Exception ignored) {}
                }
                return true;
            }
        });
        webView.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view,
                    ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (pendingImage != null) pendingImage.onReceiveValue(null);
                pendingImage = callback;
                try {
                    Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
                    pick.setType("image/*");
                    pick.addCategory(Intent.CATEGORY_OPENABLE);
                    startActivityForResult(Intent.createChooser(pick, "انتخاب تصویر"), REQUEST_IMAGE);
                    return true;
                } catch (Exception e) {
                    pendingImage = null;
                    callback.onReceiveValue(null);
                    return false;
                }
            }
            @Override public boolean onJsConfirm(WebView view, String url,
                    String message, JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                    .setMessage(message)
                    .setPositiveButton("بله", (dialog, which) -> result.confirm())
                    .setNegativeButton("خیر", (dialog, which) -> result.cancel())
                    .setOnCancelListener(dialog -> result.cancel())
                    .show();
                return true;
            }
        });
        setContentView(webView);
        try (InputStream input = getAssets().open("index.html");
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            int len;
            while ((len = input.read(buffer)) != -1) output.write(buffer,0,len);
            String html = new String(output.toByteArray(), StandardCharsets.UTF_8);
            webView.loadDataWithBaseURL("https://appassets.androidplatform.net/",
                    html, "text/html", "UTF-8", null);
            webView.postDelayed(() -> handleInvite(getIntent()), 1200);
        } catch (Exception e) {
            Toast.makeText(this, "خطا در اجرای بازی: " + e.getMessage(),
                    Toast.LENGTH_LONG).show();
        }
    }

    private void handleInvite(Intent intent) {
        if (intent == null || intent.getData() == null || webView == null) return;
        String code = intent.getData().getQueryParameter("room");
        if (code != null && code.matches("[A-Za-z0-9]{8}")) {
            webView.evaluateJavascript(
                "document.getElementById('joinCode').value='" + code.toUpperCase() + "';", null);
        }
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleInvite(intent);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode,resultCode,data);
        if (requestCode == REQUEST_IMAGE && pendingImage != null) {
            pendingImage.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode,data));
            pendingImage = null;
        }
    }

    @Override public void onBackPressed() {
        if (webView != null) {
            webView.evaluateJavascript(
                "(window.GS_handleBack && window.GS_handleBack()) ? true : false",
                value -> { if (!"true".equals(value)) MainActivity.super.onBackPressed(); });
        } else {
            super.onBackPressed();
        }
    }

    private class NativeBridge {
        @JavascriptInterface public void share(String text) {
            runOnUiThread(() -> {
                Intent send = new Intent(Intent.ACTION_SEND);
                send.setType("text/plain");
                send.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(send, "ارسال دعوت بازی"));
            });
        }
        @JavascriptInterface public void copy(String text) {
            runOnUiThread(() -> {
                ClipboardManager clipboard = (ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
                clipboard.setPrimaryClip(ClipData.newPlainText("Golden Snake",text));
                Toast.makeText(MainActivity.this, "کپی شد", Toast.LENGTH_SHORT).show();
            });
        }
    }

    @Override protected void onDestroy() {
        if (webView != null) {
            webView.removeJavascriptInterface("NativeBridge");
            webView.destroy();
        }
        super.onDestroy();
    }
}
'''
}

def main():
    html = Path("index.html").read_text(encoding="utf-8")
    if 'adminOverlay' not in html or 'task_get' not in html:
        raise SystemExit("Game frontend is missing the activity editor or player API")
    FILES["app/src/main/assets/index.html"] = html
    for name, contents in FILES.items():
        dest = Path(name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(contents, encoding="utf-8")
        print("Generated", name)
    print("Android source ready; run: gradle :app:assembleDebug")

if __name__ == "__main__":
    main()
