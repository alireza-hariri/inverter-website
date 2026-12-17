import { apiRequest, asObject, withFields } from "./api";

export type InquiryInput = {
  name: string;
  mobile: string;
  email?: string;
  message: string;
  service?: string;
  language?: string;
  photo?: File;
};

export type InquiryResult = {
  id: number;
  name: string;
  mobile: string;
  language: string;
  status: string;
  created_at: string;
};

export function submitInquiry(input: InquiryInput) {
  let body: InquiryInput | FormData = input;
  if (input.photo) {
    const formData = new FormData();
    for (const [key, value] of Object.entries(input)) {
      if (key !== "photo" && value !== undefined) formData.append(key, value);
    }
    formData.append("photo", input.photo);
    body = formData;
  }
  return apiRequest("/contact-inquiries/", (v, e) => {
    const r = asObject(v, e);
    withFields(r, e, ["id", "name"]);
    return r as unknown as InquiryResult;
  }, { method: "POST", body });
}
