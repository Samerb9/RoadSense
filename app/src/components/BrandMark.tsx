import { Image, type ImageStyle, type StyleProp } from 'react-native';

/** The RoadSense mark. Blue on the page, or white (`onAccent`) on a blue fill. */
export function BrandMark({ size = 40, onAccent = false, style }: { size?: number; onAccent?: boolean; style?: StyleProp<ImageStyle> }) {
  return (
    <Image
      source={onAccent ? require('../../assets/brand/mark.png') : require('../../assets/brand/mark-blue.png')}
      resizeMode="contain"
      accessibilityElementsHidden
      importantForAccessibility="no"
      style={[{ width: size, height: size }, style]}
    />
  );
}
