const Button = ({ children, ...props }) => {
  return (
    <button {...props} style={{ padding: "10px 16px" }}>
      {children}
    </button>
  );
};

export default Button;