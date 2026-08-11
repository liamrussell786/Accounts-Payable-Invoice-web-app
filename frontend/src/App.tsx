import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ApprovalRoutingPage } from "./pages/ApprovalRouting";
import { CreditorReconciliationPage } from "./pages/CreditorReconciliation";
import { DashboardPage } from "./pages/Dashboard";
import { InvoiceDetailPage } from "./pages/InvoiceDetail";
import { InvoiceQueuePage } from "./pages/InvoiceQueue";
import { NewInvoicePage } from "./pages/NewInvoice";
import { PaymentRunBuilderPage } from "./pages/PaymentRunBuilder";
import { QueryLogPage } from "./pages/QueryLog";

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<InvoiceQueuePage />} />
        <Route path="/approval-routing" element={<ApprovalRoutingPage />} />
        <Route path="/query-log" element={<QueryLogPage />} />
        <Route path="/payment-run" element={<PaymentRunBuilderPage />} />
        <Route path="/reconciliation" element={<CreditorReconciliationPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/invoices/new" element={<NewInvoicePage />} />
        <Route path="/invoices/:id" element={<InvoiceDetailPage />} />
      </Routes>
    </Layout>
  );
}

export default App;
