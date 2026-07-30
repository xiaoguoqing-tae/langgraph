from app.config import Settings


def test_runtime_llm_config_falls_back_to_env_values() -> None:
    settings = Settings(
        llm_base_url="https://env.example.com/v1",
        llm_model="env-model",
        llm_api_key="env-key",
    )

    settings.configure_llm(
        model="custom-model",
        base_url="https://custom.example.com/v1",
        api_key="custom-key",
    )
    assert settings.llm_model == "custom-model"
    assert settings.llm_api_key == "custom-key"
    assert settings.llm_key_source == "custom"

    settings.configure_llm(model="", base_url="", api_key="")
    assert settings.llm_model == "env-model"
    assert settings.llm_base_url == "https://env.example.com/v1"
    assert settings.llm_api_key == "env-key"
    assert settings.llm_config_source == "env"
    assert settings.llm_key_source == "env"
