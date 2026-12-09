import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { PublicWebsite } from "./pages/PublicWebsite";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { CustomerPortalPage } from "./pages/CustomerPortalPage";
import { CrmLoginPage } from "./pages/CrmLoginPage";
import { CrmLayout } from "./pages/CrmLayout";
import {
  AboutPage,
  ContactPage,
  PrivacyPage,
  ServicesPage,
  TermsPage,
} from "./pages/InfoPages";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Customer-Facing Pages */}
          <Route path="/" element={<PublicWebsite />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/privacy" element={<PrivacyPage />} />
          <Route path="/terms" element={<TermsPage />} />

          {/* Customer Authentication & Portal */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route
            path="/portal"
            element={
              <ProtectedRoute>
                <CustomerPortalPage />
              </ProtectedRoute>
            }
          />

          {/* Staff Authentication & Protected CRM */}
          <Route path="/crm/login" element={<CrmLoginPage />} />
          <Route
            path="/crm"
            element={
              <ProtectedRoute requireStaff>
                <CrmLayout />
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
