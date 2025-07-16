import React, { useEffect } from 'react';
import { Globe } from 'lucide-react';

declare global {
  interface Window {
    google: any;
    googleTranslateElementInit: () => void;
  }
}

const GoogleTranslate: React.FC = () => {
  useEffect(() => {
    // Define the initialization function
    window.googleTranslateElementInit = () => {
      // Clear any existing translation widget elements
      const element = document.getElementById('google_translate_element');
      if (element) {
        element.innerHTML = "";
        
        new window.google.translate.TranslateElement({
          pageLanguage: 'en',
          includedLanguages: 'ml,pa,bn,en,hi,gu,ta,te,or,mr,kok,ks,kn,ne,mni,as,ni,ao',
          layout: window.google.translate.TranslateElement.InlineLayout.SIMPLE,
          autoDisplay: false
        }, 'google_translate_element');
      }
    };

    // Load the Google Translate script
    const script = document.createElement('script');
    script.type = 'text/javascript';
    script.src = '//translate.google.com/translate_a/element.js?cb=googleTranslateElementInit';
    script.async = true;
    
    // Check if script is already loaded
    const existingScript = document.querySelector('script[src*="translate.google.com"]');
    if (!existingScript) {
      document.head.appendChild(script);
    } else {
      // If script exists, just initialize
      if (window.google && window.google.translate) {
        window.googleTranslateElementInit();
      }
    }

    return () => {
      // Cleanup function
      const element = document.getElementById('google_translate_element');
      if (element) {
        element.innerHTML = "";
      }
    };
  }, []);

  return (
    <div className="flex items-center space-x-2">
      <Globe className="w-4 h-4 text-gray-600" />
      <div id="google_translate_element" className="google-translate-widget"></div>
    </div>
  );
};

export default GoogleTranslate;