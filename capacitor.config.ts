import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'br.com.verbum.lectio',
  appName: 'VERBUM',
  webDir: 'frontend',
  server: {
    androidScheme: 'https',
    iosScheme: 'https',
  },
  plugins: {
    SplashScreen: {
      launchShowDuration: 1800,
      backgroundColor: '#0F1D33',
      showSpinner: false,
    },
  },
};

export default config;
