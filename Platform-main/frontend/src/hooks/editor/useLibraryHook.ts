import React from "react";
import useDebouncedEffect from "../useDebouncedEffect";

export type TProps = {
  scripts?: string[],
  styles?: string[],
  isAvailable: () => boolean,
}

export type TUseLibraryHook = {
  isLoading: boolean,
  isLoaded: boolean,
  error: string | null,
}

function getErrorMessage(error: unknown): string {
  if (typeof error === "string" && error.length > 0) {
    return error;
  }

  if (error instanceof Error && error.message.length > 0) {
    return error.message;
  }

  return "An error occurred while loading library.";
}

function normalizeUrl(url: string): string {
  try {
    return new URL(url, window.location.href).toString();
  } catch (e) {
    return url;
  }
}

function loadScript(src: string): Promise<void> {
  return new Promise<void>((resolve, reject) => {
    const targetUrl = normalizeUrl(src);
    const existedScript = Array.from(document.getElementsByTagName("script"))
      .find((script) => {
        const scriptSrc = script.src || script.getAttribute("src") || "";
        return scriptSrc === src || scriptSrc === targetUrl;
      });

    const onLoad = () => {
      if (existedScript) {
        existedScript.dataset.aixblockLoaded = "true";
      }
      resolve();
    };

    const onError = () => {
      reject(new Error(`Failed to load script: ${src}`));
    };

    if (existedScript) {
      if (existedScript.dataset.aixblockLoaded === "true") {
        resolve();
        return;
      }

      existedScript.addEventListener("load", onLoad, { once: true });
      existedScript.addEventListener("error", onError, { once: true });
      return;
    }

    const script = document.createElement("script");
    script.type = "text/javascript";
    script.src = src;
    script.onload = () => {
      script.dataset.aixblockLoaded = "true";
      resolve();
    };
    script.onerror = () => {
      reject(new Error(`Failed to load script: ${src}`));
    };
    document.head.appendChild(script);
  });
}

function loadStyle(href: string): Promise<void> {
  return new Promise<void>((resolve, reject) => {
    const targetUrl = normalizeUrl(href);
    const existedStyle = Array.from(document.getElementsByTagName("link"))
      .find((link) => {
        const linkHref = link.href || link.getAttribute("href") || "";
        return linkHref === href || linkHref === targetUrl;
      });

    const onLoad = () => {
      if (existedStyle) {
        existedStyle.dataset.aixblockLoaded = "true";
      }
      resolve();
    };

    const onError = () => {
      reject(new Error(`Failed to load stylesheet: ${href}`));
    };

    if (existedStyle) {
      if (existedStyle.dataset.aixblockLoaded === "true") {
        resolve();
        return;
      }

      existedStyle.addEventListener("load", onLoad, { once: true });
      existedStyle.addEventListener("error", onError, { once: true });
      return;
    }

    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.type = "text/css";
    link.href = href;
    link.onload = () => {
      link.dataset.aixblockLoaded = "true";
      resolve();
    };
    link.onerror = () => {
      reject(new Error(`Failed to load stylesheet: ${href}`));
    };
    document.head.appendChild(link);
  });
}

export default function useLibraryHook({scripts, styles, isAvailable}: TProps): TUseLibraryHook {
  const [isLoading, setLoading] = React.useState(false);
  const [isLoaded, setLoaded] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  useDebouncedEffect(() => {
    const scriptList = (scripts ?? []).filter(Boolean);
    const styleList = (styles ?? []).filter(Boolean);

    setError(null);

    if (isAvailable()) {
      setLoading(false);
      setLoaded(true);
      return;
    }

    if (scriptList.length === 0 && styleList.length === 0) {
      setLoading(false);
      setLoaded(false);
      return;
    }

    setLoading(true);
    let isCancelled = false;

    Promise.all([
      ...scriptList.map(loadScript),
      ...styleList.map(loadStyle),
    ])
      .then(() => {
        if (isCancelled) {
          return;
        }

        if (isAvailable()) {
          setLoaded(true);
          setError(null);
        } else {
          setLoaded(false);
          setError("Failed to load library.");
        }
      })
      .catch((e: unknown) => {
        if (isCancelled) {
          return;
        }

        setLoaded(false);
        setError(getErrorMessage(e));
      })
      .finally(() => {
        if (isCancelled) {
          return;
        }

        setLoading(false);
      });

    return () => {
      isCancelled = true;
    };
  }, [scripts, styles, isAvailable]);

  return React.useMemo(() => {
    return {
      isLoading,
      isLoaded,
      error,
    };
  }, [
    isLoading,
    isLoaded,
    error,
  ]);
}
