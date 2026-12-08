export interface WhatsAppShareResult {
  method: "web_share_file" | "download_and_attach" | "cancelled";
  message: string;
}

export function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Share a Kundli PDF using user-controlled Web Share API (file sharing) when supported,
 * or gracefully fall back to downloading the PDF and guiding the staff member to attach it in WhatsApp.
 */
export async function sharePdfToWhatsApp(
  pdfUrl: string,
  filename: string,
  personName: string
): Promise<WhatsAppShareResult> {
  const res = await fetch(pdfUrl, { credentials: "include", cache: "no-store" });
  if (!res.ok) {
    throw new Error("Could not fetch the Kundli PDF for sharing.");
  }
  const blob = await res.blob();
  const file = new File([blob], filename, { type: "application/pdf" });

  const nav = navigator as Navigator & {
    canShare?: (data: ShareData) => boolean;
  };

  if (typeof nav.share === "function" && typeof nav.canShare === "function" && nav.canShare({ files: [file] })) {
    try {
      await nav.share({
        title: `Kundli - ${personName}`,
        text: `Branded Kundli PDF for ${personName} (Vedic Jyotish Sansthan Prayagraj)`,
        files: [file],
      });
      return {
        method: "web_share_file",
        message: "Shared via your device share sheet. Confirm delivery in WhatsApp.",
      };
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return {
          method: "cancelled",
          message: "Share sheet was cancelled before sending.",
        };
      }
      // Fall through to download-and-attach if browser rejects file sharing at runtime
    }
  }

  triggerBlobDownload(blob, filename);
  return {
    method: "download_and_attach",
    message: `Direct PDF file sharing is not supported by this browser. "${filename}" has been downloaded — open WhatsApp (Web or Desktop) and attach the downloaded PDF file.`,
  };
}
