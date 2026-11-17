import type { ConfigContext, ExpoConfig } from 'expo/config';

/**
 * Builds with APP_VARIANT=development become "RoadSense Dev" (com.chris.roadsense.dev),
 * so the dev client installs next to the real app instead of replacing it, with its own data.
 */
const isDev = process.env.APP_VARIANT === 'development';

export default ({ config }: ConfigContext): ExpoConfig => ({
  ...(config as ExpoConfig),
  name: isDev ? 'RoadSense Dev' : 'RoadSense',
  scheme: isDev ? 'roadsense-dev' : 'roadsense',
  ios: {
    ...config.ios,
    bundleIdentifier: isDev ? 'com.chris.roadsense.dev' : 'com.chris.roadsense',
  },
  android: {
    ...config.android,
    package: isDev ? 'com.chris.roadsense.dev' : 'com.chris.roadsense',
  },
});
