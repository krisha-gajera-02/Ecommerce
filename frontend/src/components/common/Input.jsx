const Input = ({ label, ...props }) => {
  return (
    <div style={{ marginBottom: "1rem" }}>
      <label>{label}</label>
      <input {...props} style={{ width: "100%", padding: "8px" }} />
    </div>
  );
};

export default Input;