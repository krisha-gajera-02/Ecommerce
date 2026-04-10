// src/components/layout/Footer.jsx
const Footer = () => {
  return (
    <footer
      style={{
        marginTop: "2rem",
        padding: "1rem",
        borderTop: "1px solid #130b0b",
        textAlign: "center",
      }}
    >
      <p>© {new Date().getFullYear()} Ecommerce App. All rights reserved.</p>
    </footer>
  );
};

export default Footer;