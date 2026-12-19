// Bundled by the build (esbuild) into www/iap.js for the store apps only.
// Exposes the in-app purchase plugin as window.CdvPurchase for the game in index.html.
import * as M from 'capacitor-plugin-cdv-purchase';
const C = M.CdvPurchase || {};
window.CdvPurchase = Object.assign({}, C, {
  store: M.store || C.store,
  ProductType: M.ProductType || C.ProductType,
  Platform: M.Platform || C.Platform,
  ErrorCode: M.ErrorCode || C.ErrorCode,
});

// Native "rate this app" sheet (App Store / Google Play), used by the game after a won operation.
import { InAppReview } from '@capacitor-community/in-app-review';
window.InAppReview = InAppReview;
