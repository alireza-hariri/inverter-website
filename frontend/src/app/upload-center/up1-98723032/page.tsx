import type { Metadata } from "next";
import UploadCenterForm from "./upload-form";

export const metadata: Metadata = {
  title: "File transfer",
  robots: { index: false, follow: false },
};

/**
 * An unlisted file-drop page. Nothing links here and robots are told to stay
 * away; the access control is the secret in the URL fragment, which browsers
 * never send to the server and which the backend re-checks on every upload.
 */
export default function UploadCenterPage() {
  return <UploadCenterForm />;
}
