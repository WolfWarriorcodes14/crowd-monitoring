import LoginBox from "./LoginBox"
import "./LoginScreen.css"

function LoginScreen({ onLoginSuccess }) {
    return (
        <div className="loginScreen">
            <LoginBox onLoginSuccess={onLoginSuccess} />
        </div>
    )
}

export default LoginScreen
