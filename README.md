# Family Finance Android

Personal and family income and expense tracker for Android, powered by Supabase.

## Android APK
A GitHub Actions workflow builds a debug APK on pushes to `main` and on manual dispatch. Open the repository Actions tab, select **Build Family Finance Android APK**, and download the `family-finance-debug-apk` artifact after a successful run.

## Configuration
The workflow injects the existing Supabase project URL and browser-safe publishable key at build time. Never add a Supabase service-role key to this client application.

## Initial use
Create one account and create the family workspace. A second family member can be invited later using the in-app join flow.
